-- FoodSaver AI PostgreSQL Schema (foodsaver_db)
-- Reference DDL matching SQLAlchemy ORM models in backend/app/models/models.py

CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    hashed_password VARCHAR(255) NOT NULL,
    role VARCHAR(50) NOT NULL DEFAULT 'owner',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS restaurants (
    id SERIAL PRIMARY KEY,
    owner_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name VARCHAR(150) NOT NULL,
    cuisine_type VARCHAR(100) NOT NULL DEFAULT 'Multi-Cuisine',
    location VARCHAR(255) NOT NULL DEFAULT '',
    phone VARCHAR(30) NOT NULL DEFAULT '',
    operating_hours VARCHAR(100) NOT NULL DEFAULT '10:00 AM - 11:00 PM',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS menu_items (
    id SERIAL PRIMARY KEY,
    restaurant_id INTEGER NOT NULL REFERENCES restaurants(id) ON DELETE CASCADE,
    name VARCHAR(150) NOT NULL,
    category VARCHAR(80) NOT NULL DEFAULT 'Main Course',
    selling_price NUMERIC(10, 2) NOT NULL CHECK (selling_price >= 0),
    cost_price NUMERIC(10, 2) NOT NULL DEFAULT 0.00,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_menu_item_restaurant_name UNIQUE (restaurant_id, name)
);

CREATE TABLE IF NOT EXISTS daily_sales (
    id SERIAL PRIMARY KEY,
    restaurant_id INTEGER NOT NULL REFERENCES restaurants(id) ON DELETE CASCADE,
    menu_item_id INTEGER NOT NULL REFERENCES menu_items(id) ON DELETE CASCADE,
    sale_date DATE NOT NULL,
    quantity_sold INTEGER NOT NULL CHECK (quantity_sold >= 0),
    unit_price NUMERIC(10, 2) NOT NULL,
    total_revenue NUMERIC(12, 2) NOT NULL,
    notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_daily_sale_item_date UNIQUE (restaurant_id, menu_item_id, sale_date)
);
CREATE INDEX IF NOT EXISTS ix_daily_sales_rest_date ON daily_sales(restaurant_id, sale_date);

CREATE TABLE IF NOT EXISTS ingredients (
    id SERIAL PRIMARY KEY,
    restaurant_id INTEGER NOT NULL REFERENCES restaurants(id) ON DELETE CASCADE,
    name VARCHAR(120) NOT NULL,
    unit VARCHAR(30) NOT NULL DEFAULT 'kg',
    current_stock DOUBLE PRECISION NOT NULL DEFAULT 0.0 CHECK (current_stock >= 0),
    reorder_level DOUBLE PRECISION NOT NULL DEFAULT 5.0,
    unit_cost NUMERIC(10, 2) NOT NULL DEFAULT 0.00,
    expiry_date DATE,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_ingredient_restaurant_name UNIQUE (restaurant_id, name)
);

CREATE TABLE IF NOT EXISTS recipes (
    id SERIAL PRIMARY KEY,
    restaurant_id INTEGER NOT NULL REFERENCES restaurants(id) ON DELETE CASCADE,
    menu_item_id INTEGER NOT NULL REFERENCES menu_items(id) ON DELETE CASCADE,
    ingredient_id INTEGER NOT NULL REFERENCES ingredients(id) ON DELETE CASCADE,
    quantity_required DOUBLE PRECISION NOT NULL CHECK (quantity_required > 0),
    CONSTRAINT uq_recipe_item_ingredient UNIQUE (menu_item_id, ingredient_id)
);

CREATE TABLE IF NOT EXISTS food_waste (
    id SERIAL PRIMARY KEY,
    restaurant_id INTEGER NOT NULL REFERENCES restaurants(id) ON DELETE CASCADE,
    menu_item_id INTEGER NOT NULL REFERENCES menu_items(id) ON DELETE CASCADE,
    waste_date DATE NOT NULL,
    quantity_wasted INTEGER NOT NULL CHECK (quantity_wasted >= 0),
    planned_quantity INTEGER NOT NULL DEFAULT 0,
    reason VARCHAR(120) NOT NULL DEFAULT 'Over-preparation',
    is_simulated BOOLEAN NOT NULL DEFAULT FALSE,
    notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_food_waste_rest_date ON food_waste(restaurant_id, waste_date);

CREATE TABLE IF NOT EXISTS inventory_transactions (
    id SERIAL PRIMARY KEY,
    restaurant_id INTEGER NOT NULL REFERENCES restaurants(id) ON DELETE CASCADE,
    ingredient_id INTEGER NOT NULL REFERENCES ingredients(id) ON DELETE CASCADE,
    transaction_type VARCHAR(30) NOT NULL,
    quantity_change DOUBLE PRECISION NOT NULL,
    notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_inv_tx_rest_created ON inventory_transactions(restaurant_id, created_at);

CREATE TABLE IF NOT EXISTS demand_predictions (
    id SERIAL PRIMARY KEY,
    restaurant_id INTEGER NOT NULL REFERENCES restaurants(id) ON DELETE CASCADE,
    menu_item_id INTEGER NOT NULL REFERENCES menu_items(id) ON DELETE CASCADE,
    forecast_date DATE NOT NULL,
    predicted_quantity DOUBLE PRECISION NOT NULL,
    recommended_prep_quantity INTEGER NOT NULL,
    model_version VARCHAR(80) NOT NULL DEFAULT 'rf_v1',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_prediction_item_date UNIQUE (restaurant_id, menu_item_id, forecast_date)
);
CREATE INDEX IF NOT EXISTS ix_demand_pred_rest_date ON demand_predictions(restaurant_id, forecast_date);
