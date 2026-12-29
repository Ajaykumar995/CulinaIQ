"""Recipe management endpoints linking menu items to required ingredients."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user, verify_restaurant_access
from app.db.database import get_db
from app.models import Ingredient, MenuItem, Recipe, User
from app.schemas.schemas import RecipeCreate, RecipeOut

router = APIRouter(prefix="/api/restaurants/{restaurant_id}/recipes", tags=["Recipes"])


@router.get("", response_model=list[RecipeOut])
def list_recipes(
    restaurant_id: int,
    menu_item_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    verify_restaurant_access(db, restaurant_id, current_user)
    query = (
        db.query(Recipe, MenuItem.name, Ingredient.name, Ingredient.unit)
        .join(MenuItem, Recipe.menu_item_id == MenuItem.id)
        .join(Ingredient, Recipe.ingredient_id == Ingredient.id)
        .filter(Recipe.restaurant_id == restaurant_id)
    )
    if menu_item_id:
        query = query.filter(Recipe.menu_item_id == menu_item_id)
    rows = query.order_by(MenuItem.name, Ingredient.name).all()
    return [
        RecipeOut(
            id=r.id,
            restaurant_id=r.restaurant_id,
            menu_item_id=r.menu_item_id,
            menu_item_name=dish_name,
            ingredient_id=r.ingredient_id,
            ingredient_name=ing_name,
            unit=unit,
            quantity_required=float(r.quantity_required),
        )
        for r, dish_name, ing_name, unit in rows
    ]


@router.post("", response_model=RecipeOut, status_code=status.HTTP_201_CREATED)
def upsert_recipe(
    restaurant_id: int,
    payload: RecipeCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    verify_restaurant_access(db, restaurant_id, current_user)
    dish = (
        db.query(MenuItem)
        .filter(MenuItem.id == payload.menu_item_id, MenuItem.restaurant_id == restaurant_id)
        .first()
    )
    ing = (
        db.query(Ingredient)
        .filter(Ingredient.id == payload.ingredient_id, Ingredient.restaurant_id == restaurant_id)
        .first()
    )
    if not dish or not ing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Menu item or ingredient not found in this restaurant",
        )

    existing = (
        db.query(Recipe)
        .filter(
            Recipe.menu_item_id == payload.menu_item_id,
            Recipe.ingredient_id == payload.ingredient_id,
        )
        .first()
    )
    if existing:
        existing.quantity_required = payload.quantity_required
        recipe = existing
    else:
        recipe = Recipe(
            restaurant_id=restaurant_id,
            menu_item_id=payload.menu_item_id,
            ingredient_id=payload.ingredient_id,
            quantity_required=payload.quantity_required,
        )
        db.add(recipe)
    db.commit()
    db.refresh(recipe)
    return RecipeOut(
        id=recipe.id,
        restaurant_id=recipe.restaurant_id,
        menu_item_id=recipe.menu_item_id,
        menu_item_name=dish.name,
        ingredient_id=recipe.ingredient_id,
        ingredient_name=ing.name,
        unit=ing.unit,
        quantity_required=float(recipe.quantity_required),
    )


@router.delete("/{recipe_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_recipe(
    restaurant_id: int,
    recipe_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    verify_restaurant_access(db, restaurant_id, current_user)
    recipe = (
        db.query(Recipe)
        .filter(Recipe.id == recipe_id, Recipe.restaurant_id == restaurant_id)
        .first()
    )
    if not recipe:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recipe entry not found")
    db.delete(recipe)
    db.commit()
