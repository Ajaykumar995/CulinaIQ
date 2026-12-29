"""Safe schema migration for FoodSaver AI v2 features (preserves all existing records)."""

import os
import psycopg
from dotenv import load_dotenv

load_dotenv("backend/.env")

conn = psycopg.connect(
    host=os.getenv("DB_HOST"),
    port=os.getenv("DB_PORT"),
    dbname=os.getenv("DB_NAME"),
    user=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),
)
with conn.cursor() as cur:
    cur.execute("ALTER TABLE food_waste ALTER COLUMN menu_item_id DROP NOT NULL;")
    cur.execute(
        "ALTER TABLE food_waste ADD COLUMN IF NOT EXISTS ingredient_id INTEGER REFERENCES ingredients(id) ON DELETE CASCADE;"
    )
    cur.execute(
        "ALTER TABLE food_waste ADD COLUMN IF NOT EXISTS waste_type VARCHAR(20) NOT NULL DEFAULT 'dish';"
    )
    cur.execute("ALTER TABLE food_waste ALTER COLUMN quantity_wasted TYPE DOUBLE PRECISION;")
    cur.execute(
        "ALTER TABLE food_waste ADD COLUMN IF NOT EXISTS unit VARCHAR(30) NOT NULL DEFAULT 'portions';"
    )
    cur.execute(
        "ALTER TABLE food_waste ADD COLUMN IF NOT EXISTS estimated_loss NUMERIC(10, 2) NOT NULL DEFAULT 0.00;"
    )
conn.commit()
conn.close()
print("Migration completed safely!")
