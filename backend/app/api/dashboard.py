"""Dashboard KPIs, Actual vs Predicted charts, Weekly/Monthly analytics, Waste, and Smart Recommendations."""

from collections import defaultdict
from datetime import date, timedelta
from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.security import get_current_user, verify_restaurant_access
from app.db.database import get_db
from app.models import (
    DailySale,
    DemandPrediction,
    FoodWaste,
    Ingredient,
    InventoryTransaction,
    MenuItem,
    User,
)
from app.services.ml_service import generate_restaurant_forecast

router = APIRouter(prefix="/api/restaurants/{restaurant_id}/dashboard", tags=["Dashboard"])


@router.get("")
def get_dashboard_summary(
    restaurant_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    verify_restaurant_access(db, restaurant_id, current_user)
    today = date.today()
    tomorrow = today + timedelta(days=1)

    total_dishes = (
        db.query(func.count(MenuItem.id))
        .filter(MenuItem.restaurant_id == restaurant_id, MenuItem.is_active.is_(True))
        .scalar()
        or 0
    )

    latest_sale_date = (
        db.query(func.max(DailySale.sale_date))
        .filter(DailySale.restaurant_id == restaurant_id)
        .scalar()
    )
    latest_sales_portions = 0
    latest_sales_revenue = 0.0
    if latest_sale_date:
        agg_sales = (
            db.query(
                func.coalesce(func.sum(DailySale.quantity_sold), 0),
                func.coalesce(func.sum(DailySale.total_revenue), 0.0),
            )
            .filter(
                DailySale.restaurant_id == restaurant_id,
                DailySale.sale_date == latest_sale_date,
            )
            .first()
        )
        latest_sales_portions = int(agg_sales[0])
        latest_sales_revenue = round(float(agg_sales[1]), 2)

    try:
        forecast = generate_restaurant_forecast(db, restaurant_id, tomorrow)
    except FileNotFoundError:
        forecast = {
            "total_predicted_portions": 0.0,
            "total_recommended_prep": 0,
            "smart_recommendations": [],
        }
    tomorrow_predicted = forecast["total_predicted_portions"]
    tomorrow_prep = forecast["total_recommended_prep"]

    # Waste breakdown & financial loss
    actual_waste_agg = (
        db.query(
            func.coalesce(func.sum(FoodWaste.quantity_wasted), 0.0),
            func.coalesce(func.sum(FoodWaste.estimated_loss), 0.0),
        )
        .filter(FoodWaste.restaurant_id == restaurant_id, FoodWaste.is_simulated.is_(False))
        .first()
    )
    sim_waste_agg = (
        db.query(
            func.coalesce(func.sum(FoodWaste.quantity_wasted), 0.0),
            func.coalesce(func.sum(FoodWaste.estimated_loss), 0.0),
        )
        .filter(FoodWaste.restaurant_id == restaurant_id, FoodWaste.is_simulated.is_(True))
        .first()
    )
    actual_waste = round(float(actual_waste_agg[0]), 2)
    actual_waste_loss = round(float(actual_waste_agg[1]), 2)
    simulated_waste = round(float(sim_waste_agg[0]), 2)

    # Inventory alerts
    ingredients = db.query(Ingredient).filter(Ingredient.restaurant_id == restaurant_id).all()
    low_stock_count = sum(1 for i in ingredients if float(i.current_stock) <= float(i.reorder_level))
    near_expiry_count = sum(
        1 for i in ingredients if i.expiry_date and i.expiry_date <= today + timedelta(days=5)
    )

    # Last 14 days Actual vs Predicted chart
    cutoff = today - timedelta(days=14)
    sales_by_date = dict(
        db.query(DailySale.sale_date, func.sum(DailySale.quantity_sold))
        .filter(DailySale.restaurant_id == restaurant_id, DailySale.sale_date >= cutoff)
        .group_by(DailySale.sale_date)
        .all()
    )
    preds_by_date = dict(
        db.query(DemandPrediction.forecast_date, func.sum(DemandPrediction.predicted_quantity))
        .filter(DemandPrediction.restaurant_id == restaurant_id, DemandPrediction.forecast_date >= cutoff)
        .group_by(DemandPrediction.forecast_date)
        .all()
    )
    all_dates = sorted(set(sales_by_date.keys()) | set(preds_by_date.keys()))
    actual_vs_predicted = [
        {
            "date": d.isoformat(),
            "actual": int(sales_by_date[d]) if d in sales_by_date else None,
            "predicted": round(float(preds_by_date[d]), 1) if d in preds_by_date else None,
        }
        for d in all_dates
    ]

    # Weekly & Monthly sales analytics
    all_sales = (
        db.query(DailySale.sale_date, DailySale.quantity_sold, DailySale.total_revenue)
        .filter(DailySale.restaurant_id == restaurant_id)
        .all()
    )
    weekly_map = defaultdict(lambda: {"portions": 0, "revenue": 0.0})
    monthly_map = defaultdict(lambda: {"portions": 0, "revenue": 0.0})
    for s_date, qty, rev in all_sales:
        yr, wk, _ = s_date.isocalendar()
        wk_key = f"{yr}-W{wk:02d}"
        mo_key = s_date.strftime("%Y-%m")
        weekly_map[wk_key]["portions"] += int(qty)
        weekly_map[wk_key]["revenue"] = round(weekly_map[wk_key]["revenue"] + float(rev), 2)
        monthly_map[mo_key]["portions"] += int(qty)
        monthly_map[mo_key]["revenue"] = round(monthly_map[mo_key]["revenue"] + float(rev), 2)

    # Top-selling dishes (14 days)
    top_dishes_rows = (
        db.query(MenuItem.name, func.sum(DailySale.quantity_sold).label("total_sold"))
        .join(DailySale, DailySale.menu_item_id == MenuItem.id)
        .filter(DailySale.restaurant_id == restaurant_id, DailySale.sale_date >= cutoff)
        .group_by(MenuItem.id, MenuItem.name)
        .order_by(func.sum(DailySale.quantity_sold).desc())
        .limit(5)
        .all()
    )
    top_dishes = [{"name": name, "sold": int(total)} for name, total in top_dishes_rows]

    # Most-wasted dishes
    most_wasted_rows = (
        db.query(
            MenuItem.name,
            func.sum(FoodWaste.quantity_wasted).label("wasted"),
            func.sum(FoodWaste.estimated_loss).label("loss"),
        )
        .join(FoodWaste, FoodWaste.menu_item_id == MenuItem.id)
        .filter(FoodWaste.restaurant_id == restaurant_id, FoodWaste.waste_type == "dish")
        .group_by(MenuItem.id, MenuItem.name)
        .order_by(func.sum(FoodWaste.quantity_wasted).desc())
        .limit(5)
        .all()
    )
    most_wasted_dishes = [
        {"name": n, "wasted": round(float(w), 1), "loss": round(float(l), 2)}
        for n, w, l in most_wasted_rows
    ]

    # Recent inventory activities
    recent_tx = (
        db.query(InventoryTransaction, Ingredient.name)
        .join(Ingredient, InventoryTransaction.ingredient_id == Ingredient.id)
        .filter(InventoryTransaction.restaurant_id == restaurant_id)
        .order_by(InventoryTransaction.created_at.desc())
        .limit(6)
        .all()
    )
    recent_activities = [
        {
            "id": tx.id,
            "type": tx.transaction_type,
            "ingredient": ing_name,
            "quantity_change": tx.quantity_change,
            "notes": tx.notes or "",
            "created_at": tx.created_at.isoformat(),
        }
        for tx, ing_name in recent_tx
    ]

    return {
        "total_dishes": total_dishes,
        "latest_sale_date": latest_sale_date.isoformat() if latest_sale_date else None,
        "latest_sales_portions": latest_sales_portions,
        "latest_sales_revenue": latest_sales_revenue,
        "tomorrow_date": tomorrow.isoformat(),
        "tomorrow_predicted_portions": tomorrow_predicted,
        "tomorrow_recommended_prep": tomorrow_prep,
        "actual_waste_portions": actual_waste,
        "actual_waste_loss": actual_waste_loss,
        "simulated_waste_portions": simulated_waste,
        "total_ingredients": len(ingredients),
        "low_stock_count": low_stock_count,
        "near_expiry_count": near_expiry_count,
        "actual_vs_predicted": actual_vs_predicted,
        "weekly_sales": [{"period": k, **v} for k, v in sorted(weekly_map.items())[-8:]],
        "monthly_sales": [{"period": k, **v} for k, v in sorted(monthly_map.items())[-6:]],
        "top_dishes": top_dishes,
        "most_wasted_dishes": most_wasted_dishes,
        "smart_recommendations": forecast["smart_recommendations"][:8],
        "recent_activities": recent_activities,
    }
