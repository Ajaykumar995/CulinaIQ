"""Database initialization and sample seed data script for FoodSaver AI.

NOTE: All records created by this script are clearly labeled SAMPLE DATA for development.
"""

import random
import sys
from datetime import date, timedelta
from pathlib import Path

import bcrypt

# Allow importing backend/app modules
ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR / "backend"))

from app.db.database import Base, SessionLocal, engine
from app.models import (
    DailySale,
    FoodWaste,
    Ingredient,
    InventoryTransaction,
    MenuItem,
    Recipe,
    Restaurant,
    User,
)


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def init_and_seed() -> None:
    print("Creating database tables in foodsaver_db...")
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        existing_user = db.query(User).filter(User.email == "demo@foodsaver.ai").first()
        if existing_user:
            print("Sample data already exists (demo@foodsaver.ai). Skipping seed.")
            return

        # 1. Sample User
        demo_user = User(
            full_name="Ajay Kumar (Demo Owner)",
            email="demo@foodsaver.ai",
            hashed_password=hash_password("Demo@1234"),
            role="owner",
        )
        db.add(demo_user)
        db.flush()

        # 2. Sample Restaurants
        r1 = Restaurant(
            owner_id=demo_user.id,
            name="Spice Garden Kitchen",
            cuisine_type="Indian & Biryani",
            location="MG Road, Bengaluru",
            phone="+91-9876543210",
            operating_hours="11:00 AM - 11:00 PM",
        )
        r2 = Restaurant(
            owner_id=demo_user.id,
            name="Urban Bowl Cloud Kitchen",
            cuisine_type="Healthy Bowls & Wraps",
            location="Indiranagar, Bengaluru",
            phone="+91-9876500001",
            operating_hours="10:00 AM - 11:30 PM",
        )
        db.add_all([r1, r2])
        db.flush()

        # 3. Sample Menu Items
        r1_dishes = [
            MenuItem(restaurant_id=r1.id, name="Chicken Biryani", category="Main Course", selling_price=12.50, cost_price=5.20),
            MenuItem(restaurant_id=r1.id, name="Paneer Butter Masala", category="Main Course", selling_price=10.50, cost_price=4.10),
            MenuItem(restaurant_id=r1.id, name="Butter Chicken", category="Main Course", selling_price=13.00, cost_price=5.50),
            MenuItem(restaurant_id=r1.id, name="Garlic Naan", category="Breads", selling_price=2.50, cost_price=0.60),
            MenuItem(restaurant_id=r1.id, name="Mango Lassi", category="Beverages", selling_price=4.00, cost_price=1.20),
        ]
        r2_dishes = [
            MenuItem(restaurant_id=r2.id, name="Grilled Chicken Bowl", category="Bowls", selling_price=11.00, cost_price=4.50),
            MenuItem(restaurant_id=r2.id, name="Tofu Teriyaki Bowl", category="Bowls", selling_price=10.00, cost_price=3.80),
            MenuItem(restaurant_id=r2.id, name="Falafel Wrap", category="Wraps", selling_price=8.50, cost_price=3.10),
            MenuItem(restaurant_id=r2.id, name="Cold Brew Coffee", category="Beverages", selling_price=3.75, cost_price=0.90),
        ]
        db.add_all(r1_dishes + r2_dishes)
        db.flush()

        today = date.today()

        # 4. Sample Ingredients (including low-stock & near-expiry for alerts)
        r1_ingredients = {
            "Basmati Rice": Ingredient(restaurant_id=r1.id, name="Basmati Rice", unit="kg", current_stock=25.0, reorder_level=10.0, unit_cost=2.20, expiry_date=today + timedelta(days=90)),
            "Chicken": Ingredient(restaurant_id=r1.id, name="Chicken", unit="kg", current_stock=8.0, reorder_level=12.0, unit_cost=4.80, expiry_date=today + timedelta(days=2)),
            "Onions": Ingredient(restaurant_id=r1.id, name="Onions", unit="kg", current_stock=18.0, reorder_level=8.0, unit_cost=0.90, expiry_date=today + timedelta(days=14)),
            "Paneer": Ingredient(restaurant_id=r1.id, name="Paneer", unit="kg", current_stock=4.5, reorder_level=5.0, unit_cost=5.50, expiry_date=today + timedelta(days=3)),
            "Tomato Puree": Ingredient(restaurant_id=r1.id, name="Tomato Puree", unit="liter", current_stock=12.0, reorder_level=4.0, unit_cost=1.80, expiry_date=today + timedelta(days=30)),
            "Wheat Flour": Ingredient(restaurant_id=r1.id, name="Wheat Flour", unit="kg", current_stock=20.0, reorder_level=6.0, unit_cost=0.80, expiry_date=today + timedelta(days=60)),
            "Mango Pulp": Ingredient(restaurant_id=r1.id, name="Mango Pulp", unit="liter", current_stock=6.0, reorder_level=3.0, unit_cost=3.00, expiry_date=today + timedelta(days=4)),
        }
        r2_ingredients = {
            "Quinoa": Ingredient(restaurant_id=r2.id, name="Quinoa", unit="kg", current_stock=14.0, reorder_level=5.0, unit_cost=3.40, expiry_date=today + timedelta(days=120)),
            "Chicken Breast": Ingredient(restaurant_id=r2.id, name="Chicken Breast", unit="kg", current_stock=6.0, reorder_level=8.0, unit_cost=5.20, expiry_date=today + timedelta(days=2)),
            "Tofu": Ingredient(restaurant_id=r2.id, name="Tofu", unit="kg", current_stock=7.5, reorder_level=4.0, unit_cost=3.10, expiry_date=today + timedelta(days=5)),
            "Tortilla Wraps": Ingredient(restaurant_id=r2.id, name="Tortilla Wraps", unit="pcs", current_stock=65.0, reorder_level=30.0, unit_cost=0.35, expiry_date=today + timedelta(days=10)),
            "Coffee Beans": Ingredient(restaurant_id=r2.id, name="Coffee Beans", unit="kg", current_stock=3.0, reorder_level=2.0, unit_cost=12.00, expiry_date=today + timedelta(days=90)),
        }
        db.add_all(list(r1_ingredients.values()) + list(r2_ingredients.values()))
        db.flush()

        # 5. Sample Recipes
        recipes = [
            # Chicken Biryani
            Recipe(restaurant_id=r1.id, menu_item_id=r1_dishes[0].id, ingredient_id=r1_ingredients["Basmati Rice"].id, quantity_required=0.15),
            Recipe(restaurant_id=r1.id, menu_item_id=r1_dishes[0].id, ingredient_id=r1_ingredients["Chicken"].id, quantity_required=0.20),
            Recipe(restaurant_id=r1.id, menu_item_id=r1_dishes[0].id, ingredient_id=r1_ingredients["Onions"].id, quantity_required=0.05),
            # Paneer Butter Masala
            Recipe(restaurant_id=r1.id, menu_item_id=r1_dishes[1].id, ingredient_id=r1_ingredients["Paneer"].id, quantity_required=0.18),
            Recipe(restaurant_id=r1.id, menu_item_id=r1_dishes[1].id, ingredient_id=r1_ingredients["Tomato Puree"].id, quantity_required=0.12),
            Recipe(restaurant_id=r1.id, menu_item_id=r1_dishes[1].id, ingredient_id=r1_ingredients["Onions"].id, quantity_required=0.04),
            # Butter Chicken
            Recipe(restaurant_id=r1.id, menu_item_id=r1_dishes[2].id, ingredient_id=r1_ingredients["Chicken"].id, quantity_required=0.22),
            Recipe(restaurant_id=r1.id, menu_item_id=r1_dishes[2].id, ingredient_id=r1_ingredients["Tomato Puree"].id, quantity_required=0.14),
            # Garlic Naan
            Recipe(restaurant_id=r1.id, menu_item_id=r1_dishes[3].id, ingredient_id=r1_ingredients["Wheat Flour"].id, quantity_required=0.10),
            # Mango Lassi
            Recipe(restaurant_id=r1.id, menu_item_id=r1_dishes[4].id, ingredient_id=r1_ingredients["Mango Pulp"].id, quantity_required=0.15),
            # Restaurant 2
            Recipe(restaurant_id=r2.id, menu_item_id=r2_dishes[0].id, ingredient_id=r2_ingredients["Quinoa"].id, quantity_required=0.12),
            Recipe(restaurant_id=r2.id, menu_item_id=r2_dishes[0].id, ingredient_id=r2_ingredients["Chicken Breast"].id, quantity_required=0.18),
            Recipe(restaurant_id=r2.id, menu_item_id=r2_dishes[1].id, ingredient_id=r2_ingredients["Quinoa"].id, quantity_required=0.12),
            Recipe(restaurant_id=r2.id, menu_item_id=r2_dishes[1].id, ingredient_id=r2_ingredients["Tofu"].id, quantity_required=0.16),
            Recipe(restaurant_id=r2.id, menu_item_id=r2_dishes[2].id, ingredient_id=r2_ingredients["Tortilla Wraps"].id, quantity_required=1.0),
            Recipe(restaurant_id=r2.id, menu_item_id=r2_dishes[3].id, ingredient_id=r2_ingredients["Coffee Beans"].id, quantity_required=0.025),
        ]
        db.add_all(recipes)

        # 6. Sample 60 days of Historical Daily Sales (deterministic seed)
        rng = random.Random(42)
        base_volumes = {
            r1_dishes[0].id: 55,
            r1_dishes[1].id: 36,
            r1_dishes[2].id: 42,
            r1_dishes[3].id: 85,
            r1_dishes[4].id: 30,
            r2_dishes[0].id: 45,
            r2_dishes[1].id: 28,
            r2_dishes[2].id: 34,
            r2_dishes[3].id: 50,
        }
        all_dishes = r1_dishes + r2_dishes
        sales_rows = []
        for days_ago in range(60, 0, -1):
            d = today - timedelta(days=days_ago)
            is_weekend = d.weekday() >= 5
            weekend_mult = 1.32 if is_weekend else 1.0
            for dish in all_dishes:
                base = base_volumes[dish.id]
                # Occasional zero-sales day (~3% chance)
                if rng.random() < 0.03:
                    qty = 0
                else:
                    qty = max(1, int(round(base * weekend_mult * rng.uniform(0.8, 1.2))))
                sales_rows.append(
                    DailySale(
                        restaurant_id=dish.restaurant_id,
                        menu_item_id=dish.id,
                        sale_date=d,
                        quantity_sold=qty,
                        unit_price=float(dish.selling_price),
                        total_revenue=round(qty * float(dish.selling_price), 2),
                        notes="SAMPLE DATA: Historical sales record",
                    )
                )
        db.add_all(sales_rows)

        # 7. Sample Food Waste (clearly marked is_simulated=True)
        waste_rows = []
        for days_ago in [1, 2, 4, 6, 9, 12]:
            d = today - timedelta(days=days_ago)
            for dish in [r1_dishes[0], r1_dishes[1], r2_dishes[0]]:
                wasted = rng.randint(2, 7)
                planned = base_volumes[dish.id] + 10
                waste_rows.append(
                    FoodWaste(
                        restaurant_id=dish.restaurant_id,
                        menu_item_id=dish.id,
                        waste_date=d,
                        quantity_wasted=wasted,
                        planned_quantity=planned,
                        reason=rng.choice(["Over-preparation", "Demand drop", "End-of-day surplus"]),
                        is_simulated=True,
                        notes="SIMULATED DEMO DATA: Sample waste record for analytics",
                    )
                )
        db.add_all(waste_rows)

        # 8. Sample Inventory Transactions
        tx_rows = [
            InventoryTransaction(
                restaurant_id=r1.id,
                ingredient_id=r1_ingredients["Basmati Rice"].id,
                transaction_type="purchase",
                quantity_change=25.0,
                notes="SAMPLE DATA: Initial stock purchase",
            ),
            InventoryTransaction(
                restaurant_id=r1.id,
                ingredient_id=r1_ingredients["Chicken"].id,
                transaction_type="purchase",
                quantity_change=15.0,
                notes="SAMPLE DATA: Weekly poultry delivery",
            ),
            InventoryTransaction(
                restaurant_id=r1.id,
                ingredient_id=r1_ingredients["Chicken"].id,
                transaction_type="usage",
                quantity_change=-7.0,
                notes="SAMPLE DATA: Kitchen preparation usage",
            ),
        ]
        db.add_all(tx_rows)

        db.commit()
        print("Database tables created and sample data seeded successfully!")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    init_and_seed()
