"""Reports summary and CSV export endpoints."""

import csv
import io
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.security import get_current_user, verify_restaurant_access
from app.db.database import get_db
from app.models import DailySale, DemandPrediction, FoodWaste, Ingredient, MenuItem, User

router = APIRouter(prefix="/api/restaurants/{restaurant_id}/reports", tags=["Reports"])


@router.get("/summary")
def reports_summary(
    restaurant_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    verify_restaurant_access(db, restaurant_id, current_user)

    # Predicted vs Actual comparison where both exist for same date & dish
    comparison_rows = (
        db.query(
            DemandPrediction.forecast_date,
            MenuItem.name,
            DemandPrediction.predicted_quantity,
            DailySale.quantity_sold,
        )
        .join(MenuItem, DemandPrediction.menu_item_id == MenuItem.id)
        .outerjoin(
            DailySale,
            (DailySale.menu_item_id == DemandPrediction.menu_item_id)
            & (DailySale.sale_date == DemandPrediction.forecast_date)
            & (DailySale.restaurant_id == restaurant_id),
        )
        .filter(DemandPrediction.restaurant_id == restaurant_id)
        .order_by(DemandPrediction.forecast_date.desc(), MenuItem.name)
        .limit(50)
        .all()
    )

    # Category revenue summary
    cat_rows = (
        db.query(
            MenuItem.category,
            func.sum(DailySale.quantity_sold).label("portions"),
            func.sum(DailySale.total_revenue).label("revenue"),
        )
        .join(DailySale, DailySale.menu_item_id == MenuItem.id)
        .filter(DailySale.restaurant_id == restaurant_id)
        .group_by(MenuItem.category)
        .all()
    )

    return {
        "predicted_vs_actual": [
            {
                "date": r[0].isoformat(),
                "dish": r[1],
                "predicted": round(float(r[2]), 2),
                "actual": int(r[3]) if r[3] is not None else None,
            }
            for r in comparison_rows
        ],
        "category_breakdown": [
            {
                "category": r[0],
                "portions": int(r[1]),
                "revenue": round(float(r[2]), 2),
            }
            for r in cat_rows
        ],
    }


@router.get("/export")
def export_csv(
    restaurant_id: int,
    report_type: str = Query(pattern="^(sales|waste|inventory|predictions)$"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    verify_restaurant_access(db, restaurant_id, current_user)
    buf = io.StringIO()
    writer = csv.writer(buf)

    if report_type == "sales":
        writer.writerow(["Date", "Dish", "Category", "Quantity Sold", "Unit Price", "Total Revenue"])
        rows = (
            db.query(DailySale, MenuItem.name, MenuItem.category)
            .join(MenuItem, DailySale.menu_item_id == MenuItem.id)
            .filter(DailySale.restaurant_id == restaurant_id)
            .order_by(DailySale.sale_date.desc())
            .all()
        )
        for s, name, cat in rows:
            writer.writerow([s.sale_date.isoformat(), name, cat, s.quantity_sold, float(s.unit_price), float(s.total_revenue)])

    elif report_type == "waste":
        writer.writerow(["Date", "Dish", "Quantity Wasted", "Planned Quantity", "Reason", "Simulated Data"])
        rows = (
            db.query(FoodWaste, MenuItem.name)
            .join(MenuItem, FoodWaste.menu_item_id == MenuItem.id)
            .filter(FoodWaste.restaurant_id == restaurant_id)
            .order_by(FoodWaste.waste_date.desc())
            .all()
        )
        for w, name in rows:
            writer.writerow([w.waste_date.isoformat(), name, w.quantity_wasted, w.planned_quantity, w.reason, w.is_simulated])

    elif report_type == "inventory":
        writer.writerow(["Ingredient", "Unit", "Current Stock", "Reorder Level", "Unit Cost", "Expiry Date"])
        rows = db.query(Ingredient).filter(Ingredient.restaurant_id == restaurant_id).order_by(Ingredient.name).all()
        for ing in rows:
            writer.writerow([ing.name, ing.unit, ing.current_stock, ing.reorder_level, float(ing.unit_cost), ing.expiry_date.isoformat() if ing.expiry_date else ""])

    elif report_type == "predictions":
        writer.writerow(["Forecast Date", "Dish", "Predicted Quantity", "Recommended Prep", "Model Version"])
        rows = (
            db.query(DemandPrediction, MenuItem.name)
            .join(MenuItem, DemandPrediction.menu_item_id == MenuItem.id)
            .filter(DemandPrediction.restaurant_id == restaurant_id)
            .order_by(DemandPrediction.forecast_date.desc())
            .all()
        )
        for p, name in rows:
            writer.writerow([p.forecast_date.isoformat(), name, p.predicted_quantity, p.recommended_prep_quantity, p.model_version])
    else:
        raise HTTPException(status_code=400, detail="Unsupported report type")

    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=foodsaver_{report_type}_report.csv"},
    )
