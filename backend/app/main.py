"""FoodSaver AI - FastAPI Application Entry Point."""

import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import (
    auth,
    dashboard,
    forecast,
    inventory,
    menu,
    recipes,
    reports,
    restaurants,
    sales,
    waste,
)
from app.core.config import get_settings
from app.db.database import Base, engine
from app.services.ml_service import get_model, get_model_metrics

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Ensure tables exist and warm up ML model on startup
    Base.metadata.create_all(bind=engine)
    try:
        get_model()
        get_model_metrics()
    except FileNotFoundError:
        pass
    yield


app = FastAPI(
    title=settings.APP_NAME,
    description="AI-Powered Restaurant Food Demand Forecasting & Waste Management System",
    version="1.0.0",
    lifespan=lifespan,
)

cors_origins = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(restaurants.router)
app.include_router(menu.router)
app.include_router(sales.router)
app.include_router(inventory.router)
app.include_router(recipes.router)
app.include_router(forecast.router)
app.include_router(waste.router)
app.include_router(dashboard.router)
app.include_router(reports.router)


@app.get("/health", tags=["Health"])
def health_check():
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "environment": settings.APP_ENV,
    }
