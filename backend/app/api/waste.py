"""Food Waste tracking, financial loss calculation, daily/weekly/monthly analytics, and waste risk classification."""

from collections import defaultdict
from datetime import date, timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.security import get_current_user, verify_restaurant_access
from app.db.database import get_db
from app.models import DemandPrediction, FoodWaste, Ingredient, MenuItem, User
from app.schemas.schemas import FoodWasteCreate, FoodWasteOut

router = APIRouter(prefix="/api/restaurants/{restaurant_id}/waste", tags=["Food Waste"])


def _serialize_waste(
    w: FoodWaste, dish_name: str | None, ing_name: str | None
) -> FoodWasteOut:
    item_name = dish_name if w.waste_type == "dish" else (ing_name or dish_name or "Unknown")
    return FoodWasteOut(
        id=w.id,
        restaurant_id=w.restaurant_id,
        waste_type=w.waste_type,
        menu_item_id=w.menu_item_id,
        menu_item_name=dish_name,
        ingredient_id=w.ingredient_id,
        ingredient_name=ing_name,
        item_name=item_name,
        waste_date=w.waste_date,
        quantity_wasted=float(w.quantity_wasted),
        unit=w.unit,
        planned_quantity=w.planned_quantity,
        estimated_loss=float(w.estimated_loss),
        reason=w.reason,
        is_simulated=w.is_simulated,
        notes=w.notes,
    )


@router.get("", response_model=list[FoodWasteOut])
def list_waste(
    restaurant_id: int,
    waste_type: str | None = None,
    limit: int = 200,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    verify_restaurant_access(db, restaurant_id, current_user)
    query = (
        db.query(FoodWaste, MenuItem.name, Ingredient.name)
        .outerjoin(MenuItem, FoodWaste.menu_item_id == MenuItem.id)
        .outerjoin(Ingredient, FoodWaste.ingredient_id == Ingredient.id)
        .filter(FoodWaste.restaurant_id == restaurant_id)
    )
    if waste_type in {"dish", "ingredient"}:
        query = query.filter(FoodWaste.waste_type == waste_type)

    rows = query.order_by(FoodWaste.waste_date.desc(), FoodWaste.id.desc()).limit(limit).all()
    return [_serialize_waste(w, dish_name, ing_name) for w, dish_name, ing_name in rows]


@router.post("", response_model=FoodWasteOut, status_code=status.HTTP_201_CREATED)
def record_waste(
    restaurant_id: int,
    payload: FoodWasteCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    verify_restaurant_access(db, restaurant_id, current_user)

    dish_name = None
    ing_name = None
    unit = payload.unit
    computed_loss = payload.estimated_loss

    if payload.waste_type == "dish":
        if not payload.menu_item_id:
            raise HTTPException(status_code=400, detail="menu_item_id is required for dish waste")
        dish = (
            db.query(MenuItem)
            .filter(MenuItem.id == payload.menu_item_id, MenuItem.restaurant_id == restaurant_id)
            .first()
        )
        if not dish:
            raise HTTPException(status_code=404, detail="Menu item not found")
        dish_name = dish.name
        unit = payload.unit or "portions"
        if computed_loss is None:
            unit_val = float(dish.cost_price) if float(dish.cost_price) > 0 else float(dish.selling_price)
            computed_loss = round(payload.quantity_wasted * unit_val, 2)
    else:
        if not payload.ingredient_id:
            raise HTTPException(status_code=400, detail="ingredient_id is required for ingredient waste")
        ing = (
            db.query(Ingredient)
            .filter(Ingredient.id == payload.ingredient_id, Ingredient.restaurant_id == restaurant_id)
            .first()
        )
        if not ing:
            raise HTTPException(status_code=404, detail="Ingredient not found")
        ing_name = ing.name
        unit = payload.unit or ing.unit
        if computed_loss is None:
            computed_loss = round(payload.quantity_wasted * float(ing.unit_cost), 2)

    record = FoodWaste(
        restaurant_id=restaurant_id,
        waste_type=payload.waste_type,
        menu_item_id=payload.menu_item_id if payload.waste_type == "dish" else None,
        ingredient_id=payload.ingredient_id if payload.waste_type == "ingredient" else None,
        waste_date=payload.waste_date,
        quantity_wasted=payload.quantity_wasted,
        unit=unit,
        planned_quantity=payload.planned_quantity,
        estimated_loss=computed_loss or 0.0,
        reason=payload.reason,
        is_simulated=payload.is_simulated,
        notes=payload.notes,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return _serialize_waste(record, dish_name, ing_name)


@router.delete("/{waste_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_waste(
    restaurant_id: int,
    waste_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    verify_restaurant_access(db, restaurant_id, current_user)
    record = (
        db.query(FoodWaste)
        .filter(FoodWaste.id == waste_id, FoodWaste.restaurant_id == restaurant_id)
        .first()
    )
    if not record:
        raise HTTPException(status_code=404, detail="Waste record not found")
    db.delete(record)
    db.commit()


@router.get("/analytics")
def waste_analytics(
    restaurant_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Daily, weekly, and monthly waste analytics, financial loss, and top wasted dishes/ingredients."""
    verify_restaurant_access(db, restaurant_id, current_user)
    rows = (
        db.query(FoodWaste, MenuItem.name, Ingredient.name)
        .outerjoin(MenuItem, FoodWaste.menu_item_id == MenuItem.id)
        .outerjoin(Ingredient, FoodWaste.ingredient_id == Ingredient.id)
        .filter(FoodWaste.restaurant_id == restaurant_id)
        .order_by(FoodWaste.waste_date.asc())
        .all()
    )

    daily_map: dict[str, dict] = defaultdict(lambda: {"quantity": 0.0, "loss": 0.0})
    weekly_map: dict[str, dict] = defaultdict(lambda: {"quantity": 0.0, "loss": 0.0})
    monthly_map: dict[str, dict] = defaultdict(lambda: {"quantity": 0.0, "loss": 0.0})
    dish_map: dict[str, dict] = defaultdict(lambda: {"quantity": 0.0, "loss": 0.0, "unit": "portions"})
    ing_map: dict[str, dict] = defaultdict(lambda: {"quantity": 0.0, "loss": 0.0, "unit": "kg"})

    actual_qty = 0.0
    actual_loss = 0.0
    simulated_qty = 0.0
    simulated_loss = 0.0

    for w, dish_name, ing_name in rows:
        qty = float(w.quantity_wasted)
        loss = float(w.estimated_loss)
        if w.is_simulated:
            simulated_qty += qty
            simulated_loss += loss
        else:
            actual_qty += qty
            actual_loss += loss

        d_key = w.waste_date.isoformat()
        iso_year, iso_week, _ = w.waste_date.isocalendar()
        w_key = f"{iso_year}-W{iso_week:02d}"
        m_key = w.waste_date.strftime("%Y-%m")

        for bucket, key in [(daily_map, d_key), (weekly_map, w_key), (monthly_map, m_key)]:
            bucket[key]["quantity"] = round(bucket[key]["quantity"] + qty, 2)
            bucket[key]["loss"] = round(bucket[key]["loss"] + loss, 2)

        if w.waste_type == "dish" and dish_name:
            dish_map[dish_name]["quantity"] = round(dish_map[dish_name]["quantity"] + qty, 2)
            dish_map[dish_name]["loss"] = round(dish_map[dish_name]["loss"] + loss, 2)
            dish_map[dish_name]["unit"] = w.unit
        elif w.waste_type == "ingredient" and ing_name:
            ing_map[ing_name]["quantity"] = round(ing_map[ing_name]["quantity"] + qty, 2)
            ing_map[ing_name]["loss"] = round(ing_map[ing_name]["loss"] + loss, 2)
            ing_map[ing_name]["unit"] = w.unit

    return {
        "summary": {
            "actual_wasted_quantity": round(actual_qty, 2),
            "actual_financial_loss": round(actual_loss, 2),
            "simulated_wasted_quantity": round(simulated_qty, 2),
            "simulated_financial_loss": round(simulated_loss, 2),
            "total_records": len(rows),
        },
        "daily": [{"period": k, **v} for k, v in sorted(daily_map.items())[-30:]],
        "weekly": [{"period": k, **v} for k, v in sorted(weekly_map.items())[-12:]],
        "monthly": [{"period": k, **v} for k, v in sorted(monthly_map.items())[-12:]],
        "top_wasted_dishes": sorted(
            [{"name": k, **v} for k, v in dish_map.items()],
            key=lambda x: x["quantity"],
            reverse=True,
        )[:6],
        "top_wasted_ingredients": sorted(
            [{"name": k, **v} for k, v in ing_map.items()],
            key=lambda x: x["quantity"],
            reverse=True,
        )[:6],
    }


@router.get("/risk-analysis")
def waste_risk_analysis(
    restaurant_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Waste risk classification using actual labelled waste records and transparent business rules."""
    verify_restaurant_access(db, restaurant_id, current_user)
    tomorrow = date.today() + timedelta(days=1)

    dishes = (
        db.query(MenuItem)
        .filter(MenuItem.restaurant_id == restaurant_id, MenuItem.is_active.is_(True))
        .all()
    )
    preds = {
        p.menu_item_id: p
        for p in db.query(DemandPrediction)
        .filter(
            DemandPrediction.restaurant_id == restaurant_id,
            DemandPrediction.forecast_date == tomorrow,
        )
        .all()
    }

    results = []
    for dish in dishes:
        agg = (
            db.query(
                func.coalesce(func.sum(FoodWaste.quantity_wasted), 0.0),
                func.coalesce(func.sum(FoodWaste.planned_quantity), 0),
                func.coalesce(func.sum(FoodWaste.estimated_loss), 0.0),
                func.count(FoodWaste.id),
            )
            .filter(
                FoodWaste.restaurant_id == restaurant_id,
                FoodWaste.menu_item_id == dish.id,
                FoodWaste.waste_type == "dish",
            )
            .first()
        )
        total_wasted = round(float(agg[0]), 2)
        total_planned = int(agg[1])
        total_loss = round(float(agg[2]), 2)
        waste_events = int(agg[3])
        waste_rate_pct = round((total_wasted / total_planned) * 100, 1) if total_planned > 0 else 0.0

        if waste_rate_pct >= 12.0 or total_wasted >= 20:
            risk_level = "High"
            rule_reason = f"High waste rate ({waste_rate_pct}% across {waste_events} records, ₹{total_loss} loss)"
        elif waste_rate_pct >= 6.0 or total_wasted >= 8:
            risk_level = "Medium"
            rule_reason = f"Moderate waste rate ({waste_rate_pct}% across {waste_events} records)"
        else:
            risk_level = "Low"
            rule_reason = "Waste rate within healthy range (< 6%)"

        pred = preds.get(dish.id)
        results.append(
            {
                "menu_item_id": dish.id,
                "menu_item_name": dish.name,
                "category": dish.category,
                "total_wasted_portions": total_wasted,
                "total_financial_loss": total_loss,
                "waste_rate_pct": waste_rate_pct,
                "predicted_demand_tomorrow": round(pred.predicted_quantity, 1) if pred else None,
                "recommended_prep_tomorrow": pred.recommended_prep_quantity if pred else None,
                "risk_level": risk_level,
                "rule_reason": rule_reason,
            }
        )

    return sorted(results, key=lambda r: (r["waste_rate_pct"], r["total_wasted_portions"]), reverse=True)
