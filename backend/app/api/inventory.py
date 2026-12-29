"""Ingredient inventory management, expiry alerts, and stock adjustment transactions."""

from datetime import date, timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user, verify_restaurant_access
from app.db.database import get_db
from app.models import Ingredient, InventoryTransaction, User
from app.schemas.schemas import (
    IngredientCreate,
    IngredientOut,
    IngredientUpdate,
    InventoryTransactionOut,
    StockAdjust,
)

router = APIRouter(prefix="/api/restaurants/{restaurant_id}", tags=["Inventory"])


def _serialize_ingredient(ing: Ingredient) -> IngredientOut:
    today = date.today()
    expiry_status = "ok"
    if ing.expiry_date:
        if ing.expiry_date < today:
            expiry_status = "expired"
        elif ing.expiry_date <= today + timedelta(days=5):
            expiry_status = "near_expiry"

    return IngredientOut(
        id=ing.id,
        restaurant_id=ing.restaurant_id,
        name=ing.name,
        unit=ing.unit,
        current_stock=float(ing.current_stock),
        reorder_level=float(ing.reorder_level),
        unit_cost=float(ing.unit_cost),
        expiry_date=ing.expiry_date,
        is_low_stock=float(ing.current_stock) <= float(ing.reorder_level),
        expiry_status=expiry_status,
        updated_at=ing.updated_at,
    )


@router.get("/ingredients", response_model=list[IngredientOut])
def list_ingredients(
    restaurant_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    verify_restaurant_access(db, restaurant_id, current_user)
    items = (
        db.query(Ingredient)
        .filter(Ingredient.restaurant_id == restaurant_id)
        .order_by(Ingredient.name)
        .all()
    )
    return [_serialize_ingredient(i) for i in items]


@router.post("/ingredients", response_model=IngredientOut, status_code=status.HTTP_201_CREATED)
def create_ingredient(
    restaurant_id: int,
    payload: IngredientCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    verify_restaurant_access(db, restaurant_id, current_user)
    existing = (
        db.query(Ingredient)
        .filter(Ingredient.restaurant_id == restaurant_id, Ingredient.name == payload.name.strip())
        .first()
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ingredient already exists in this restaurant",
        )
    ing = Ingredient(restaurant_id=restaurant_id, **payload.model_dump())
    db.add(ing)
    db.flush()
    if payload.current_stock > 0:
        db.add(
            InventoryTransaction(
                restaurant_id=restaurant_id,
                ingredient_id=ing.id,
                transaction_type="purchase",
                quantity_change=payload.current_stock,
                notes="Initial stock added",
            )
        )
    db.commit()
    db.refresh(ing)
    return _serialize_ingredient(ing)


@router.put("/ingredients/{ing_id}", response_model=IngredientOut)
def update_ingredient(
    restaurant_id: int,
    ing_id: int,
    payload: IngredientUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    verify_restaurant_access(db, restaurant_id, current_user)
    ing = (
        db.query(Ingredient)
        .filter(Ingredient.id == ing_id, Ingredient.restaurant_id == restaurant_id)
        .first()
    )
    if not ing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ingredient not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(ing, field, value)
    db.commit()
    db.refresh(ing)
    return _serialize_ingredient(ing)


@router.post("/ingredients/{ing_id}/adjust", response_model=IngredientOut)
def adjust_stock(
    restaurant_id: int,
    ing_id: int,
    payload: StockAdjust,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    verify_restaurant_access(db, restaurant_id, current_user)
    ing = (
        db.query(Ingredient)
        .filter(Ingredient.id == ing_id, Ingredient.restaurant_id == restaurant_id)
        .first()
    )
    if not ing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ingredient not found")

    new_stock = float(ing.current_stock) + payload.quantity_change
    if new_stock < 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Stock cannot drop below zero",
        )
    ing.current_stock = round(new_stock, 3)
    db.add(
        InventoryTransaction(
            restaurant_id=restaurant_id,
            ingredient_id=ing.id,
            transaction_type=payload.transaction_type,
            quantity_change=payload.quantity_change,
            notes=payload.notes,
        )
    )
    db.commit()
    db.refresh(ing)
    return _serialize_ingredient(ing)


@router.delete("/ingredients/{ing_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_ingredient(
    restaurant_id: int,
    ing_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    verify_restaurant_access(db, restaurant_id, current_user)
    ing = (
        db.query(Ingredient)
        .filter(Ingredient.id == ing_id, Ingredient.restaurant_id == restaurant_id)
        .first()
    )
    if not ing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ingredient not found")
    db.delete(ing)
    db.commit()


@router.get("/inventory-transactions", response_model=list[InventoryTransactionOut])
def list_transactions(
    restaurant_id: int,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    verify_restaurant_access(db, restaurant_id, current_user)
    rows = (
        db.query(InventoryTransaction, Ingredient.name)
        .join(Ingredient, InventoryTransaction.ingredient_id == Ingredient.id)
        .filter(InventoryTransaction.restaurant_id == restaurant_id)
        .order_by(InventoryTransaction.created_at.desc())
        .limit(limit)
        .all()
    )
    return [
        InventoryTransactionOut(
            id=tx.id,
            ingredient_id=tx.ingredient_id,
            ingredient_name=ing_name,
            transaction_type=tx.transaction_type,
            quantity_change=tx.quantity_change,
            notes=tx.notes,
            created_at=tx.created_at,
        )
        for tx, ing_name in rows
    ]
