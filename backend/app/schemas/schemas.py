"""Pydantic v2 request and response schemas for FoodSaver AI."""

from datetime import date, datetime
from pydantic import BaseModel, ConfigDict, EmailStr, Field


# --- Auth ---
class UserCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    full_name: str
    email: EmailStr
    role: str
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# --- Restaurants ---
class RestaurantBase(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    cuisine_type: str = Field(default="Multi-Cuisine", max_length=100)
    location: str = Field(default="", max_length=255)
    phone: str = Field(default="", max_length=30)
    operating_hours: str = Field(default="10:00 AM - 11:00 PM", max_length=100)


class RestaurantCreate(RestaurantBase):
    pass


class RestaurantUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=150)
    cuisine_type: str | None = Field(default=None, max_length=100)
    location: str | None = Field(default=None, max_length=255)
    phone: str | None = Field(default=None, max_length=30)
    operating_hours: str | None = Field(default=None, max_length=100)


class RestaurantOut(RestaurantBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    owner_id: int
    created_at: datetime


# --- Menu Items ---
class MenuItemBase(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    category: str = Field(default="Main Course", max_length=80)
    selling_price: float = Field(ge=0)
    cost_price: float = Field(ge=0, default=0.0)
    is_active: bool = True


class MenuItemCreate(MenuItemBase):
    pass


class MenuItemUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=150)
    category: str | None = Field(default=None, max_length=80)
    selling_price: float | None = Field(default=None, ge=0)
    cost_price: float | None = Field(default=None, ge=0)
    is_active: bool | None = None


class MenuItemOut(MenuItemBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    restaurant_id: int
    created_at: datetime


# --- Daily Sales ---
class DailySaleCreate(BaseModel):
    menu_item_id: int
    sale_date: date
    quantity_sold: int = Field(ge=0)
    mode: str = Field(default="increment", pattern="^(increment|overwrite|strict)$")
    notes: str | None = None


class DailySaleUpdate(BaseModel):
    sale_date: date | None = None
    quantity_sold: int | None = Field(default=None, ge=0)
    notes: str | None = None


class DailySaleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    restaurant_id: int
    menu_item_id: int
    menu_item_name: str | None = None
    category: str | None = None
    sale_date: date
    quantity_sold: int
    unit_price: float
    total_revenue: float
    notes: str | None = None


class CsvImportErrorRow(BaseModel):
    row: int
    reason: str


class CsvImportSummary(BaseModel):
    total_rows: int
    inserted: int
    updated: int
    skipped: int
    errors: list[CsvImportErrorRow]


# --- Ingredients & Inventory ---
class IngredientBase(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    unit: str = Field(default="kg", max_length=30)
    current_stock: float = Field(ge=0, default=0.0)
    reorder_level: float = Field(ge=0, default=5.0)
    unit_cost: float = Field(ge=0, default=0.0)
    expiry_date: date | None = None


class IngredientCreate(IngredientBase):
    pass


class IngredientUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    unit: str | None = Field(default=None, max_length=30)
    current_stock: float | None = Field(default=None, ge=0)
    reorder_level: float | None = Field(default=None, ge=0)
    unit_cost: float | None = Field(default=None, ge=0)
    expiry_date: date | None = None


class StockAdjust(BaseModel):
    transaction_type: str = Field(pattern="^(purchase|usage|adjustment|waste)$")
    quantity_change: float
    notes: str | None = None


class IngredientOut(IngredientBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    restaurant_id: int
    is_low_stock: bool = False
    expiry_status: str = "ok"
    updated_at: datetime


class InventoryTransactionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    ingredient_id: int
    ingredient_name: str | None = None
    transaction_type: str
    quantity_change: float
    notes: str | None = None
    created_at: datetime


# --- Recipes ---
class RecipeCreate(BaseModel):
    menu_item_id: int
    ingredient_id: int
    quantity_required: float = Field(gt=0)


class RecipeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    restaurant_id: int
    menu_item_id: int
    menu_item_name: str
    ingredient_id: int
    ingredient_name: str
    unit: str
    quantity_required: float


# --- Food Waste ---
class FoodWasteCreate(BaseModel):
    waste_type: str = Field(default="dish", pattern="^(dish|ingredient)$")
    menu_item_id: int | None = None
    ingredient_id: int | None = None
    waste_date: date
    quantity_wasted: float = Field(ge=0)
    unit: str = Field(default="portions", max_length=30)
    planned_quantity: int = Field(ge=0, default=0)
    estimated_loss: float | None = Field(default=None, ge=0)
    reason: str = Field(default="Over-preparation", max_length=120)
    is_simulated: bool = False
    notes: str | None = None


class FoodWasteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    restaurant_id: int
    waste_type: str
    menu_item_id: int | None = None
    menu_item_name: str | None = None
    ingredient_id: int | None = None
    ingredient_name: str | None = None
    item_name: str
    waste_date: date
    quantity_wasted: float
    unit: str
    planned_quantity: int
    estimated_loss: float
    reason: str
    is_simulated: bool
    notes: str | None = None


# --- ML Forecasting & Recommendations ---
class ForecastRequest(BaseModel):
    forecast_date: date | None = None


class ForecastItemOut(BaseModel):
    menu_item_id: int
    menu_item_name: str
    category: str
    forecast_date: date
    predicted_quantity: float
    recommended_prep_quantity: int
    recent_avg_sales: float
    model_version: str
    reason: str = ""


class IngredientRequirementOut(BaseModel):
    ingredient_id: int
    ingredient_name: str
    unit: str
    required_quantity: float
    current_stock: float
    shortfall_quantity: float
    recommended_purchase: float
    status: str
    reason: str = ""


class SmartRecommendationOut(BaseModel):
    category: str  # prep | purchase | waste_risk | expiry
    priority: str  # high | medium | info
    title: str
    action: str
    reason: str


class ForecastResponse(BaseModel):
    restaurant_id: int
    forecast_date: date
    total_predicted_portions: float
    total_recommended_prep: int
    predictions: list[ForecastItemOut]
    ingredient_recommendations: list[IngredientRequirementOut]
    smart_recommendations: list[SmartRecommendationOut] = []


class ModelMetricsOut(BaseModel):
    model_type: str
    model_version: str
    trained_at_utc: str
    train_rows: int
    test_rows: int
    split_criterion: str
    mae: float
    rmse: float
    r2: float | None = None
    mape_pct: float | None = None
    baseline_lag1_mae: float
    features: list[str]
