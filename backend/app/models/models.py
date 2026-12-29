"""SQLAlchemy ORM models for FoodSaver AI (9 core entities)."""

from datetime import date, datetime
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(50), default="owner", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    restaurants: Mapped[list["Restaurant"]] = relationship(
        back_populates="owner", cascade="all, delete-orphan"
    )


class Restaurant(Base):
    __tablename__ = "restaurants"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    owner_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    cuisine_type: Mapped[str] = mapped_column(String(100), default="Multi-Cuisine", nullable=False)
    location: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    phone: Mapped[str] = mapped_column(String(30), default="", nullable=False)
    operating_hours: Mapped[str] = mapped_column(String(100), default="10:00 AM - 11:00 PM", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    owner: Mapped["User"] = relationship(back_populates="restaurants")
    menu_items: Mapped[list["MenuItem"]] = relationship(
        back_populates="restaurant", cascade="all, delete-orphan"
    )
    ingredients: Mapped[list["Ingredient"]] = relationship(
        back_populates="restaurant", cascade="all, delete-orphan"
    )
    daily_sales: Mapped[list["DailySale"]] = relationship(
        back_populates="restaurant", cascade="all, delete-orphan"
    )
    food_waste_records: Mapped[list["FoodWaste"]] = relationship(
        back_populates="restaurant", cascade="all, delete-orphan"
    )
    demand_predictions: Mapped[list["DemandPrediction"]] = relationship(
        back_populates="restaurant", cascade="all, delete-orphan"
    )


class MenuItem(Base):
    __tablename__ = "menu_items"
    __table_args__ = (
        UniqueConstraint("restaurant_id", "name", name="uq_menu_item_restaurant_name"),
        CheckConstraint("selling_price >= 0", name="ck_menu_item_selling_price"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    restaurant_id: Mapped[int] = mapped_column(
        ForeignKey("restaurants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    category: Mapped[str] = mapped_column(String(80), nullable=False, default="Main Course")
    selling_price: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    cost_price: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False, default=0.0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    restaurant: Mapped["Restaurant"] = relationship(back_populates="menu_items")
    daily_sales: Mapped[list["DailySale"]] = relationship(
        back_populates="menu_item", cascade="all, delete-orphan"
    )
    recipes: Mapped[list["Recipe"]] = relationship(
        back_populates="menu_item", cascade="all, delete-orphan"
    )
    food_waste_records: Mapped[list["FoodWaste"]] = relationship(
        back_populates="menu_item", cascade="all, delete-orphan"
    )
    demand_predictions: Mapped[list["DemandPrediction"]] = relationship(
        back_populates="menu_item", cascade="all, delete-orphan"
    )


class DailySale(Base):
    __tablename__ = "daily_sales"
    __table_args__ = (
        UniqueConstraint("restaurant_id", "menu_item_id", "sale_date", name="uq_daily_sale_item_date"),
        CheckConstraint("quantity_sold >= 0", name="ck_daily_sale_quantity"),
        Index("ix_daily_sales_rest_date", "restaurant_id", "sale_date"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    restaurant_id: Mapped[int] = mapped_column(
        ForeignKey("restaurants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    menu_item_id: Mapped[int] = mapped_column(
        ForeignKey("menu_items.id", ondelete="CASCADE"), nullable=False, index=True
    )
    sale_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    quantity_sold: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_price: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    total_revenue: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    restaurant: Mapped["Restaurant"] = relationship(back_populates="daily_sales")
    menu_item: Mapped["MenuItem"] = relationship(back_populates="daily_sales")


class Ingredient(Base):
    __tablename__ = "ingredients"
    __table_args__ = (
        UniqueConstraint("restaurant_id", "name", name="uq_ingredient_restaurant_name"),
        CheckConstraint("current_stock >= 0", name="ck_ingredient_stock"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    restaurant_id: Mapped[int] = mapped_column(
        ForeignKey("restaurants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    unit: Mapped[str] = mapped_column(String(30), nullable=False, default="kg")
    current_stock: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    reorder_level: Mapped[float] = mapped_column(Float, nullable=False, default=5.0)
    unit_cost: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False, default=0.0)
    expiry_date: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    restaurant: Mapped["Restaurant"] = relationship(back_populates="ingredients")
    recipes: Mapped[list["Recipe"]] = relationship(
        back_populates="ingredient", cascade="all, delete-orphan"
    )
    transactions: Mapped[list["InventoryTransaction"]] = relationship(
        back_populates="ingredient", cascade="all, delete-orphan"
    )


class Recipe(Base):
    __tablename__ = "recipes"
    __table_args__ = (
        UniqueConstraint("menu_item_id", "ingredient_id", name="uq_recipe_item_ingredient"),
        CheckConstraint("quantity_required > 0", name="ck_recipe_quantity"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    restaurant_id: Mapped[int] = mapped_column(
        ForeignKey("restaurants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    menu_item_id: Mapped[int] = mapped_column(
        ForeignKey("menu_items.id", ondelete="CASCADE"), nullable=False, index=True
    )
    ingredient_id: Mapped[int] = mapped_column(
        ForeignKey("ingredients.id", ondelete="CASCADE"), nullable=False, index=True
    )
    quantity_required: Mapped[float] = mapped_column(Float, nullable=False)

    menu_item: Mapped["MenuItem"] = relationship(back_populates="recipes")
    ingredient: Mapped["Ingredient"] = relationship(back_populates="recipes")


class FoodWaste(Base):
    __tablename__ = "food_waste"
    __table_args__ = (
        CheckConstraint("quantity_wasted >= 0", name="ck_food_waste_quantity"),
        Index("ix_food_waste_rest_date", "restaurant_id", "waste_date"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    restaurant_id: Mapped[int] = mapped_column(
        ForeignKey("restaurants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    menu_item_id: Mapped[int | None] = mapped_column(
        ForeignKey("menu_items.id", ondelete="CASCADE"), nullable=True, index=True
    )
    ingredient_id: Mapped[int | None] = mapped_column(
        ForeignKey("ingredients.id", ondelete="CASCADE"), nullable=True, index=True
    )
    waste_type: Mapped[str] = mapped_column(String(20), nullable=False, default="dish")
    waste_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    quantity_wasted: Mapped[float] = mapped_column(Float, nullable=False)
    unit: Mapped[str] = mapped_column(String(30), nullable=False, default="portions")
    planned_quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    estimated_loss: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False, default=0.0)
    reason: Mapped[str] = mapped_column(String(120), nullable=False, default="Over-preparation")
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    restaurant: Mapped["Restaurant"] = relationship(back_populates="food_waste_records")
    menu_item: Mapped["MenuItem | None"] = relationship(back_populates="food_waste_records")
    ingredient: Mapped["Ingredient | None"] = relationship()


class InventoryTransaction(Base):
    __tablename__ = "inventory_transactions"
    __table_args__ = (
        Index("ix_inv_tx_rest_created", "restaurant_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    restaurant_id: Mapped[int] = mapped_column(
        ForeignKey("restaurants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    ingredient_id: Mapped[int] = mapped_column(
        ForeignKey("ingredients.id", ondelete="CASCADE"), nullable=False, index=True
    )
    transaction_type: Mapped[str] = mapped_column(
        String(30), nullable=False
    )  # purchase, usage, adjustment, waste
    quantity_change: Mapped[float] = mapped_column(Float, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    ingredient: Mapped["Ingredient"] = relationship(back_populates="transactions")


class DemandPrediction(Base):
    __tablename__ = "demand_predictions"
    __table_args__ = (
        UniqueConstraint(
            "restaurant_id", "menu_item_id", "forecast_date", name="uq_prediction_item_date"
        ),
        Index("ix_demand_pred_rest_date", "restaurant_id", "forecast_date"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    restaurant_id: Mapped[int] = mapped_column(
        ForeignKey("restaurants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    menu_item_id: Mapped[int] = mapped_column(
        ForeignKey("menu_items.id", ondelete="CASCADE"), nullable=False, index=True
    )
    forecast_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    predicted_quantity: Mapped[float] = mapped_column(Float, nullable=False)
    recommended_prep_quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    model_version: Mapped[str] = mapped_column(String(80), nullable=False, default="rf_v1")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    restaurant: Mapped["Restaurant"] = relationship(back_populates="demand_predictions")
    menu_item: Mapped["MenuItem"] = relationship(back_populates="demand_predictions")
