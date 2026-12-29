"""Daily sales recording, editing, deletion, filtering, and POS CSV import endpoints."""

import csv
import io
from datetime import date, datetime
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user, verify_restaurant_access
from app.db.database import get_db
from app.models import DailySale, Ingredient, InventoryTransaction, MenuItem, Recipe, User
from app.schemas.schemas import (
    CsvImportErrorRow,
    CsvImportSummary,
    DailySaleCreate,
    DailySaleOut,
    DailySaleUpdate,
)

router = APIRouter(prefix="/api/restaurants/{restaurant_id}/sales", tags=["Sales"])


def _serialize_sale(sale: DailySale, item_name: str, category: str) -> DailySaleOut:
    return DailySaleOut(
        id=sale.id,
        restaurant_id=sale.restaurant_id,
        menu_item_id=sale.menu_item_id,
        menu_item_name=item_name,
        category=category,
        sale_date=sale.sale_date,
        quantity_sold=sale.quantity_sold,
        unit_price=float(sale.unit_price),
        total_revenue=float(sale.total_revenue),
        notes=sale.notes,
    )


def _apply_recipe_consumption(
    db: Session,
    restaurant_id: int,
    item: MenuItem,
    portions_delta: int,
    sale_date: date,
) -> None:
    """Automatically deduct ingredient stock based on dish recipes when sales are recorded."""
    if portions_delta == 0:
        return
    recipes = (
        db.query(Recipe)
        .filter(Recipe.restaurant_id == restaurant_id, Recipe.menu_item_id == item.id)
        .all()
    )
    for rec in recipes:
        ing = db.query(Ingredient).filter(Ingredient.id == rec.ingredient_id).first()
        if not ing:
            continue
        qty_delta = round(-portions_delta * float(rec.quantity_required), 3)
        new_stock = max(0.0, round(float(ing.current_stock) + qty_delta, 3))
        actual_change = round(new_stock - float(ing.current_stock), 3)
        if actual_change != 0:
            ing.current_stock = new_stock
            db.add(
                InventoryTransaction(
                    restaurant_id=restaurant_id,
                    ingredient_id=ing.id,
                    transaction_type="usage" if actual_change < 0 else "adjustment",
                    quantity_change=actual_change,
                    notes=f"Auto-consumed from {item.name} sale ({sale_date.isoformat()})",
                )
            )


def _upsert_sale_record(
    db: Session,
    restaurant_id: int,
    item: MenuItem,
    sale_date: date,
    quantity_sold: int,
    mode: str,
    notes: str | None = None,
) -> tuple[DailySale, str]:
    """Insert, increment, overwrite, or reject duplicate sale record. Returns (sale, action)."""
    unit_price = float(item.selling_price)
    existing = (
        db.query(DailySale)
        .filter(
            DailySale.restaurant_id == restaurant_id,
            DailySale.menu_item_id == item.id,
            DailySale.sale_date == sale_date,
        )
        .first()
    )

    if existing:
        if mode == "strict":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"A sale record for '{item.name}' on {sale_date.isoformat()} already exists. Use increment or edit instead.",
            )
        old_qty = existing.quantity_sold
        new_qty = (old_qty + quantity_sold) if mode == "increment" else quantity_sold
        existing.quantity_sold = new_qty
        existing.unit_price = unit_price
        existing.total_revenue = round(new_qty * unit_price, 2)
        if notes:
            existing.notes = notes
        _apply_recipe_consumption(db, restaurant_id, item, new_qty - old_qty, sale_date)
        return existing, "updated"

    sale = DailySale(
        restaurant_id=restaurant_id,
        menu_item_id=item.id,
        sale_date=sale_date,
        quantity_sold=quantity_sold,
        unit_price=unit_price,
        total_revenue=round(quantity_sold * unit_price, 2),
        notes=notes,
    )
    db.add(sale)
    _apply_recipe_consumption(db, restaurant_id, item, quantity_sold, sale_date)
    return sale, "inserted"


@router.get("", response_model=list[DailySaleOut])
def list_sales(
    restaurant_id: int,
    start_date: date | None = None,
    end_date: date | None = None,
    menu_item_id: int | None = None,
    category: str | None = None,
    search: str | None = None,
    limit: int = 300,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    verify_restaurant_access(db, restaurant_id, current_user)
    query = (
        db.query(DailySale, MenuItem.name, MenuItem.category)
        .join(MenuItem, DailySale.menu_item_id == MenuItem.id)
        .filter(DailySale.restaurant_id == restaurant_id)
    )
    if start_date:
        query = query.filter(DailySale.sale_date >= start_date)
    if end_date:
        query = query.filter(DailySale.sale_date <= end_date)
    if menu_item_id:
        query = query.filter(DailySale.menu_item_id == menu_item_id)
    if category:
        query = query.filter(MenuItem.category == category)
    if search:
        query = query.filter(MenuItem.name.ilike(f"%{search.strip()}%"))

    rows = query.order_by(DailySale.sale_date.desc(), MenuItem.name).limit(limit).all()
    return [_serialize_sale(sale, name, cat) for sale, name, cat in rows]


@router.post("", response_model=DailySaleOut, status_code=status.HTTP_201_CREATED)
def record_daily_sale(
    restaurant_id: int,
    payload: DailySaleCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    verify_restaurant_access(db, restaurant_id, current_user)
    item = (
        db.query(MenuItem)
        .filter(MenuItem.id == payload.menu_item_id, MenuItem.restaurant_id == restaurant_id)
        .first()
    )
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Menu item not found")

    sale, _ = _upsert_sale_record(
        db=db,
        restaurant_id=restaurant_id,
        item=item,
        sale_date=payload.sale_date,
        quantity_sold=payload.quantity_sold,
        mode=payload.mode,
        notes=payload.notes,
    )
    db.commit()
    db.refresh(sale)
    return _serialize_sale(sale, item.name, item.category)


@router.put("/{sale_id}", response_model=DailySaleOut)
def update_sale(
    restaurant_id: int,
    sale_id: int,
    payload: DailySaleUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    verify_restaurant_access(db, restaurant_id, current_user)
    sale = (
        db.query(DailySale)
        .filter(DailySale.id == sale_id, DailySale.restaurant_id == restaurant_id)
        .first()
    )
    if not sale:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sale record not found")

    item = db.query(MenuItem).filter(MenuItem.id == sale.menu_item_id).first()
    if payload.sale_date is not None and payload.sale_date != sale.sale_date:
        duplicate = (
            db.query(DailySale)
            .filter(
                DailySale.restaurant_id == restaurant_id,
                DailySale.menu_item_id == sale.menu_item_id,
                DailySale.sale_date == payload.sale_date,
                DailySale.id != sale_id,
            )
            .first()
        )
        if duplicate:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"A sale record for '{item.name}' on {payload.sale_date.isoformat()} already exists.",
            )
        sale.sale_date = payload.sale_date

    if payload.quantity_sold is not None:
        sale.quantity_sold = payload.quantity_sold
        sale.total_revenue = round(payload.quantity_sold * float(sale.unit_price), 2)
    if payload.notes is not None:
        sale.notes = payload.notes

    db.commit()
    db.refresh(sale)
    return _serialize_sale(sale, item.name, item.category)


@router.delete("/{sale_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_sale(
    restaurant_id: int,
    sale_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    verify_restaurant_access(db, restaurant_id, current_user)
    sale = (
        db.query(DailySale)
        .filter(DailySale.id == sale_id, DailySale.restaurant_id == restaurant_id)
        .first()
    )
    if not sale:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sale record not found")
    db.delete(sale)
    db.commit()


@router.post("/import-csv", response_model=CsvImportSummary)
async def import_sales_csv(
    restaurant_id: int,
    file: UploadFile = File(...),
    mode: str = Form("increment"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Import daily sales from a restaurant POS CSV export (columns: date, dish, quantity, notes)."""
    verify_restaurant_access(db, restaurant_id, current_user)
    if mode not in {"increment", "overwrite", "skip"}:
        raise HTTPException(status_code=400, detail="mode must be 'increment', 'overwrite', or 'skip'")
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Please upload a valid .csv file")

    raw_bytes = await file.read()
    try:
        text = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw_bytes.decode("latin-1")

    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise HTTPException(status_code=400, detail="CSV file is empty or missing headers")

    menu_items = db.query(MenuItem).filter(MenuItem.restaurant_id == restaurant_id).all()
    dish_by_name = {m.name.strip().lower(): m for m in menu_items}

    total_rows = 0
    inserted = 0
    updated = 0
    skipped = 0
    errors: list[CsvImportErrorRow] = []

    def _pick(row_norm: dict[str, str], keys: list[str]) -> str:
        for k in keys:
            if k in row_norm and row_norm[k].strip() != "":
                return row_norm[k].strip()
        return ""

    for idx, raw_row in enumerate(reader, start=2):
        total_rows += 1
        row_norm = {str(k).strip().lower(): (v or "") for k, v in raw_row.items() if k is not None}

        date_str = _pick(row_norm, ["date", "sale_date", "order_date"])
        dish_str = _pick(row_norm, ["dish", "item", "menu_item", "dish_name", "item_name"])
        qty_str = _pick(row_norm, ["quantity", "quantity_sold", "qty", "portions", "count"])
        notes_str = _pick(row_norm, ["notes", "note", "remarks"]) or "Imported via POS CSV"

        if not date_str or not dish_str or not qty_str:
            skipped += 1
            errors.append(CsvImportErrorRow(row=idx, reason="Missing required date, dish, or quantity"))
            continue

        parsed_date = None
        for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%m/%d/%Y", "%d/%m/%Y"):
            try:
                parsed_date = datetime.strptime(date_str, fmt).date()
                break
            except ValueError:
                continue
        if not parsed_date:
            skipped += 1
            errors.append(CsvImportErrorRow(row=idx, reason=f"Invalid date format '{date_str}' (use YYYY-MM-DD)"))
            continue

        try:
            qty = int(float(qty_str))
            if qty < 0:
                raise ValueError
        except ValueError:
            skipped += 1
            errors.append(CsvImportErrorRow(row=idx, reason=f"Invalid quantity '{qty_str}'"))
            continue

        item = dish_by_name.get(dish_str.lower())
        if not item:
            skipped += 1
            errors.append(CsvImportErrorRow(row=idx, reason=f"Dish '{dish_str}' not found in restaurant menu"))
            continue

        if mode == "skip":
            exists = (
                db.query(DailySale.id)
                .filter(
                    DailySale.restaurant_id == restaurant_id,
                    DailySale.menu_item_id == item.id,
                    DailySale.sale_date == parsed_date,
                )
                .first()
            )
            if exists:
                skipped += 1
                continue

        _, action = _upsert_sale_record(
            db=db,
            restaurant_id=restaurant_id,
            item=item,
            sale_date=parsed_date,
            quantity_sold=qty,
            mode="increment" if mode == "increment" else "overwrite",
            notes=notes_str,
        )
        if action == "inserted":
            inserted += 1
        else:
            updated += 1

    db.commit()
    return CsvImportSummary(
        total_rows=total_rows,
        inserted=inserted,
        updated=updated,
        skipped=skipped,
        errors=errors[:25],
    )
