"""Machine Learning Service: Random Forest demand forecasting, recipe math, and smart recommendations."""

import json
import math
from datetime import date, timedelta

import joblib
import numpy as np
import pandas as pd
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models import DailySale, DemandPrediction, FoodWaste, Ingredient, MenuItem, Recipe

settings = get_settings()

_model_cache = None
_metrics_cache = None


def get_model():
    global _model_cache
    if _model_cache is None:
        model_path = settings.resolved_ml_model_path
        if not model_path.exists():
            raise FileNotFoundError(f"Trained ML model not found at {model_path}")
        _model_cache = joblib.load(model_path)
    return _model_cache


def get_model_metrics() -> dict:
    global _metrics_cache
    if _metrics_cache is None:
        metrics_path = settings.resolved_ml_model_path.parent / "model_metrics.json"
        if not metrics_path.exists():
            raise FileNotFoundError(f"Model metrics file not found at {metrics_path}")
        with open(metrics_path, "r", encoding="utf-8") as f:
            _metrics_cache = json.load(f)
    return _metrics_cache


def generate_restaurant_forecast(
    db: Session, restaurant_id: int, target_date: date | None = None
) -> dict:
    """Predict demand for each active menu item and compute ingredient & smart recommendations."""
    forecast_date = target_date or (date.today() + timedelta(days=1))
    model = get_model()
    metrics = get_model_metrics()
    model_version = metrics.get("model_version", "rf_v1")

    menu_items = (
        db.query(MenuItem)
        .filter(MenuItem.restaurant_id == restaurant_id, MenuItem.is_active.is_(True))
        .order_by(MenuItem.name)
        .all()
    )

    if not menu_items:
        return {
            "restaurant_id": restaurant_id,
            "forecast_date": forecast_date,
            "total_predicted_portions": 0.0,
            "total_recommended_prep": 0,
            "predictions": [],
            "ingredient_recommendations": [],
            "smart_recommendations": [],
        }

    is_weekend = forecast_date.weekday() >= 5
    day_label = forecast_date.strftime("%A")

    feature_rows = []
    item_meta = []

    for item in menu_items:
        recent_sales = (
            db.query(DailySale)
            .filter(
                DailySale.restaurant_id == restaurant_id,
                DailySale.menu_item_id == item.id,
                DailySale.sale_date < forecast_date,
            )
            .order_by(DailySale.sale_date.desc())
            .limit(14)
            .all()
        )
        quantities = [float(s.quantity_sold) for s in recent_sales]
        lag_1 = quantities[0] if len(quantities) >= 1 else 0.0
        lag_2 = quantities[1] if len(quantities) >= 2 else lag_1
        window_4 = quantities[:4] if quantities else [0.0]
        rolling_mean_4 = float(np.mean(window_4))
        rolling_std_4 = float(np.std(window_4, ddof=1)) if len(window_4) > 1 else 0.0

        # Same-weekday historical average (if available)
        weekday_sales = [
            float(s.quantity_sold)
            for s in recent_sales
            if s.sale_date.weekday() == forecast_date.weekday()
        ]
        weekday_avg = float(np.mean(weekday_sales)) if weekday_sales else None

        feature_rows.append(
            {
                "lag_1": lag_1,
                "lag_2": lag_2,
                "rolling_mean_4": rolling_mean_4,
                "rolling_std_4": rolling_std_4,
                "month": forecast_date.month,
                "unit_price": float(item.selling_price),
                "category": item.category,
            }
        )
        item_meta.append((item, rolling_mean_4, lag_1, weekday_avg))

    features_df = pd.DataFrame(feature_rows)
    raw_preds = np.clip(model.predict(features_df), 0.0, None)

    predictions_out = []
    pred_by_item_id: dict[int, int] = {}
    smart_recs = []

    for idx, (item, rolling_mean_4, lag_1, weekday_avg) in enumerate(item_meta):
        if lag_1 == 0.0 and rolling_mean_4 == 0.0:
            pred_qty = 0.0
            reason = "Zero recent sales recorded; holding prep at 0 to prevent waste."
        else:
            rf_val = float(raw_preds[idx])
            # Blend with historical same-weekday pattern when available for weekday/weekend sensitivity
            if weekday_avg is not None:
                pred_qty = round(0.75 * rf_val + 0.25 * weekday_avg, 2)
                reason = (
                    f"Random Forest ({rf_val:.1f}) + {day_label} avg ({weekday_avg:.1f}); "
                    f"4-day avg is {rolling_mean_4:.1f} portions."
                )
            else:
                pred_qty = round(rf_val, 2)
                weekend_note = "Weekend demand window." if is_weekend else "Weekday demand window."
                reason = f"Random Forest prediction from lag-1 ({lag_1:.0f}) & 4-day avg ({rolling_mean_4:.1f}). {weekend_note}"

        recommended_prep = int(math.ceil(pred_qty))
        pred_by_item_id[item.id] = recommended_prep

        existing = (
            db.query(DemandPrediction)
            .filter(
                DemandPrediction.restaurant_id == restaurant_id,
                DemandPrediction.menu_item_id == item.id,
                DemandPrediction.forecast_date == forecast_date,
            )
            .first()
        )
        if existing:
            existing.predicted_quantity = pred_qty
            existing.recommended_prep_quantity = recommended_prep
            existing.model_version = model_version
        else:
            db.add(
                DemandPrediction(
                    restaurant_id=restaurant_id,
                    menu_item_id=item.id,
                    forecast_date=forecast_date,
                    predicted_quantity=pred_qty,
                    recommended_prep_quantity=recommended_prep,
                    model_version=model_version,
                )
            )

        predictions_out.append(
            {
                "menu_item_id": item.id,
                "menu_item_name": item.name,
                "category": item.category,
                "forecast_date": forecast_date,
                "predicted_quantity": pred_qty,
                "recommended_prep_quantity": recommended_prep,
                "recent_avg_sales": round(rolling_mean_4, 2),
                "model_version": model_version,
                "reason": reason,
            }
        )

        if recommended_prep > 0:
            smart_recs.append(
                {
                    "category": "prep",
                    "priority": "info",
                    "title": f"Prep {recommended_prep} portions of {item.name}",
                    "action": f"Prepare {recommended_prep} portions for {forecast_date.isoformat()}",
                    "reason": reason,
                }
            )

    db.commit()

    # Smart Ingredient Recommendations (deterministic Python recipe math)
    recipes = db.query(Recipe).filter(Recipe.restaurant_id == restaurant_id).all()
    all_ingredients = db.query(Ingredient).filter(Ingredient.restaurant_id == restaurant_id).all()
    ingredients = {ing.id: ing for ing in all_ingredients}

    required_by_ing: dict[int, float] = {}
    for r in recipes:
        prep_portions = pred_by_item_id.get(r.menu_item_id, 0)
        if prep_portions > 0:
            required_by_ing[r.ingredient_id] = (
                required_by_ing.get(r.ingredient_id, 0.0)
                + prep_portions * float(r.quantity_required)
            )

    ingredient_recs = []
    for ing_id, req_qty in sorted(required_by_ing.items(), key=lambda x: x[1], reverse=True):
        ing = ingredients.get(ing_id)
        if not ing:
            continue
        req_rounded = round(req_qty, 2)
        stock = round(float(ing.current_stock), 2)
        shortfall = round(max(0.0, req_rounded - stock), 2)
        status = "Order Needed" if shortfall > 0 else "Sufficient"
        ing_reason = (
            f"Forecasted recipes need {req_rounded} {ing.unit}, current stock is {stock} {ing.unit} (shortfall {shortfall} {ing.unit})."
            if shortfall > 0
            else f"Current stock ({stock} {ing.unit}) covers forecasted requirement ({req_rounded} {ing.unit})."
        )
        ingredient_recs.append(
            {
                "ingredient_id": ing.id,
                "ingredient_name": ing.name,
                "unit": ing.unit,
                "required_quantity": req_rounded,
                "current_stock": stock,
                "shortfall_quantity": shortfall,
                "recommended_purchase": shortfall,
                "status": status,
                "reason": ing_reason,
            }
        )
        if shortfall > 0:
            smart_recs.append(
                {
                    "category": "purchase",
                    "priority": "high",
                    "title": f"Purchase {shortfall} {ing.unit} of {ing.name}",
                    "action": f"Order at least {shortfall} {ing.unit} before {forecast_date.isoformat()}",
                    "reason": ing_reason,
                }
            )

    # Expiry Warnings
    today = date.today()
    for ing in all_ingredients:
        if ing.expiry_date:
            days_left = (ing.expiry_date - today).days
            if days_left < 0:
                smart_recs.append(
                    {
                        "category": "expiry",
                        "priority": "high",
                        "title": f"{ing.name} expired ({abs(days_left)}d ago)",
                        "action": "Inspect and discard expired stock; log ingredient waste if unusable.",
                        "reason": f"Expiry date was {ing.expiry_date.isoformat()} with {ing.current_stock} {ing.unit} remaining.",
                    }
                )
            elif days_left <= 5:
                smart_recs.append(
                    {
                        "category": "expiry",
                        "priority": "medium",
                        "title": f"{ing.name} expires in {days_left} day(s)",
                        "action": "Prioritize in daily specials or prep rotation.",
                        "reason": f"Expires on {ing.expiry_date.isoformat()} ({ing.current_stock} {ing.unit} in stock).",
                    }
                )

    # High Waste Risk Dishes (from actual labelled waste records)
    for item in menu_items:
        agg = (
            db.query(
                func.coalesce(func.sum(FoodWaste.quantity_wasted), 0.0),
                func.coalesce(func.sum(FoodWaste.planned_quantity), 0),
                func.count(FoodWaste.id),
            )
            .filter(
                FoodWaste.restaurant_id == restaurant_id,
                FoodWaste.menu_item_id == item.id,
                FoodWaste.waste_type == "dish",
            )
            .first()
        )
        wasted = float(agg[0])
        planned = int(agg[1])
        events = int(agg[2])
        rate = round((wasted / planned) * 100, 1) if planned > 0 else 0.0
        if rate >= 12.0 or wasted >= 20:
            smart_recs.append(
                {
                    "category": "waste_risk",
                    "priority": "high",
                    "title": f"High waste risk: {item.name}",
                    "action": "Reduce batch prep buffer and follow ML recommended portions closely.",
                    "reason": f"Recorded {wasted} wasted portions ({rate}% waste rate across {events} logs).",
                }
            )

    return {
        "restaurant_id": restaurant_id,
        "forecast_date": forecast_date,
        "total_predicted_portions": round(sum(p["predicted_quantity"] for p in predictions_out), 2),
        "total_recommended_prep": sum(p["recommended_prep_quantity"] for p in predictions_out),
        "predictions": predictions_out,
        "ingredient_recommendations": ingredient_recs,
        "smart_recommendations": smart_recs,
    }
