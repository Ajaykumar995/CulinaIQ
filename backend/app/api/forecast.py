"""ML Demand Forecasting & Smart Ingredient Recommendation endpoints."""

from datetime import date, timedelta
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.security import get_current_user, verify_restaurant_access
from app.db.database import get_db
from app.models import User
from app.schemas.schemas import ForecastRequest, ForecastResponse, ModelMetricsOut
from app.services.ml_service import generate_restaurant_forecast, get_model_metrics

router = APIRouter(tags=["Demand Forecasting"])


@router.post("/api/restaurants/{restaurant_id}/forecast", response_model=ForecastResponse)
def run_forecast(
    restaurant_id: int,
    payload: ForecastRequest | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    verify_restaurant_access(db, restaurant_id, current_user)
    target_date = payload.forecast_date if payload and payload.forecast_date else (date.today() + timedelta(days=1))
    try:
        return generate_restaurant_forecast(db, restaurant_id, target_date)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc))


@router.get("/api/restaurants/{restaurant_id}/forecast", response_model=ForecastResponse)
def get_forecast(
    restaurant_id: int,
    forecast_date: date | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    verify_restaurant_access(db, restaurant_id, current_user)
    target_date = forecast_date or (date.today() + timedelta(days=1))
    try:
        return generate_restaurant_forecast(db, restaurant_id, target_date)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc))


@router.get("/api/ml/metrics", response_model=ModelMetricsOut)
def read_model_metrics(current_user: User = Depends(get_current_user)):
    try:
        return get_model_metrics()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
