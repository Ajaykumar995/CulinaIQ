# CulinaIQ (Culinary Intelligence Quotient)
- Culina – Derived from culinary, representing cooking, food preparation, restaurants and kitchen operations.
- IQ – Represents intelligence and smart decision-making powered by Artificial Intelligence and Machine Learning.

**AI-Powered Restaurant Food Demand Forecasting & Waste Management System**

CulinaIQ is a full-stack SaaS and Machine Learning application that helps restaurant owners, managers, and cloud kitchen operators forecast daily dish demand, plan ingredient purchases, and track food waste and financial loss.

---

## 1. Problem Statement

Restaurants and cloud kitchens frequently over-prepare food due to uncertain daily demand. This leads to:
- Preventable food spoilage and end-of-day dish waste
- Over-purchasing perishable ingredients
- Poor visibility into stock consumption and expiry dates
- Direct financial losses and inconsistent kitchen planning

## 2. Solution

FoodSaver AI combines historical sales tracking, recipe-level ingredient mapping, and a **Scikit-learn Random Forest Regressor** to:
1. Predict tomorrow's demand (in portions) for each active dish per restaurant.
2. Convert predicted dish demand into exact ingredient requirements using recipes and compare against current stock.
3. Automatically deduct ingredient stock when daily dish sales are recorded or imported via POS CSV.
4. Track actual dish and ingredient waste (with INR `₹` financial loss), clearly separated from any simulated demonstration data.
5. Surface explainable **Smart Recommendations** for daily prep, ingredient purchasing, near-expiry alerts, and high waste-risk dishes.

---

## 3. Core Features

- **Authentication & Multi-Restaurant Isolation:** JWT-based registration/login (`bcrypt` password hashing) where each user manages only their own restaurants.
- **Dashboard:** KPI cards, Actual vs. ML Predicted Demand line chart, Weekly/Monthly sales analytics, Top-Selling vs. Most-Wasted dishes, Inventory alerts, and Smart Recommendations.
- **Menu Management:** Add, edit, delete, and categorize dishes with selling and cost prices in INR (`₹`).
- **Sales Management & POS CSV Import:** Record daily sales with `increment`, `overwrite`, or `strict` duplicate validation, inline edit/delete, date/dish/category filters, and bulk POS CSV import with row-level error summaries.
- **Ingredient Inventory & Auto-Consumption:** Track stock, units, reorder levels, expiry dates (`ok`, `near_expiry`, `expired`), manual adjustments, and automatic recipe-based deduction when sales are recorded.
- **Recipe Management:** Link dishes to ingredients with per-portion quantities.
- **ML Demand Forecasting:** Dish-level Random Forest predictions blended with same-weekday historical averages when available, plus transparent zero-sales handling.
- **Food Waste Tracking & Analytics:** Log dish or ingredient waste, auto-calculate financial loss (`₹`), view daily/weekly/monthly trends, and inspect rule-based waste-risk classifications.
- **Reports & CSV Exports:** Compare predicted vs. actual sales and export Sales, Waste, Inventory, and Predictions as CSV.

---

## 4. Technology Stack

- **Frontend:** React 18, Vite 6, Tailwind CSS v4, React Router v7, Recharts, Axios, Lucide Icons
- **Backend:** Python 3.13, FastAPI, SQLAlchemy 2.0, Pydantic v2, `python-jose` (JWT), `bcrypt`
- **Machine Learning:** Scikit-learn (`RandomForestRegressor`), Pandas, NumPy, Joblib, Matplotlib, Seaborn
- **Database:** PostgreSQL 19 (`foodsaver_db`)

---

## 5. System Architecture

```text
┌──────────────────────────────────────────────────────────┐
│           React + Vite + Tailwind CSS Frontend           │
│   Dashboard | Menu | Sales + CSV | Forecast | Inventory  │
│   Recipes   | Waste Analytics    | Reports  | Settings   │
└───────────────────────────┬──────────────────────────────┘
                            │ REST API (JWT Bearer Auth)
                            ▼
┌──────────────────────────────────────────────────────────┐
│                  FastAPI Backend (Python)                 │
│  Auth | Restaurants | Menu | Sales | Inventory | Waste   │
│  Recipes | Dashboard | Reports | ML Inference Service     │
└──────────────┬─────────────────────────────┬─────────────┘
               │                             │
               ▼                             ▼
┌────────────────────────────┐  ┌──────────────────────────┐
│   PostgreSQL (foodsaver_db)│  │  Random Forest Pipeline  │
│   9 Relational Tables      │  │  (food_demand_model.pkl) │
└────────────────────────────┘  └──────────────────────────┘
```

---

## 6. Machine Learning Pipeline

### Dataset & Preprocessing (`ml/scripts/01_eda_and_prepare.py`)
- **Source:** Public Food Demand Forecasting dataset (`train.csv`: 456,548 weekly demand records across 145 weeks, 77 centers, and 51 meals; `meal_info.csv`: 51 meal categories and cuisines).
- **Cleaning & Transformation:** Removed duplicates, filtered non-negative `num_orders` and positive `checkout_price`, merged meal metadata, mapped `week` (`1..145`) to chronological calendar dates, and scaled weekly orders to `daily_portions = num_orders / 7.0`.
- **EDA Plots:** Saved to `ml/plots/` (`01_orders_by_category.png` through `04_price_vs_orders.png`).

### Model Training & Evaluation (`ml/scripts/02_train_model.py`)
- **Algorithm:** `RandomForestRegressor` (`n_estimators=100`, `max_depth=16`, `min_samples_leaf=4`, `random_state=42`) inside a Scikit-learn `Pipeline` with `OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1)` for `category`.
- **Features:** `lag_1`, `lag_2`, `rolling_mean_4`, `rolling_std_4`, `month`, `unit_price`, `category`.
- **Chronological Split (No Future-Data Leakage):**
  - Training set (`week <= 116`): `357,762` rows
  - Test set (`week > 116`): `95,189` rows
- **Evaluated Test Metrics** (stored in `ml/models/model_metrics.json`):
  - **MAE:** `12.0374` daily portions (beats Naive Lag-1 baseline MAE of `14.5733`)
  - **RMSE:** `29.2707` daily portions
  - **R²:** `0.6853`
  - **MAPE:** `61.21%`

### Sample Demonstration CSV
A small sample POS export is included at [`ml/datasets/sample_pos_sales.csv`](ml/datasets/sample_pos_sales.csv) with clearly labeled `SAMPLE DEMO DATA` notes for testing the **Sales → Import Sales from POS CSV** workflow.

---

## 7. Database Schema (`foodsaver_db`)

Defined in [`backend/app/models/models.py`](backend/app/models/models.py) and [`database/schema.sql`](database/schema.sql):

1. `users` — Owner accounts and `bcrypt` password hashes
2. `restaurants` — Restaurant profiles owned by a user
3. `menu_items` — Dishes, categories, selling price, cost price
4. `daily_sales` — Daily dish sales (`(restaurant_id, menu_item_id, sale_date)` unique)
5. `ingredients` — Stock levels, units, reorder levels, unit cost, expiry dates
6. `recipes` — Per-portion ingredient requirements per dish
7. `food_waste` — Dish and ingredient waste logs, estimated loss, and `is_simulated` flag
8. `inventory_transactions` — Purchase, auto-usage, and adjustment audit log
9. `demand_predictions` — Stored ML demand forecasts and recommended prep quantities

---

## 8. Backend REST API Endpoints

| Module | Endpoints |
| :--- | :--- |
| **Health** | `GET /health` |
| **Auth** | `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me` |
| **Restaurants** | `GET /api/restaurants`, `POST /api/restaurants`, `PUT /api/restaurants/{id}`, `DELETE /api/restaurants/{id}` |
| **Menu** | `GET /api/restaurants/{id}/menu`, `POST .../menu`, `PUT .../menu/{item_id}`, `DELETE .../menu/{item_id}` |
| **Sales & CSV** | `GET .../sales`, `POST .../sales`, `PUT .../sales/{sale_id}`, `DELETE .../sales/{sale_id}`, `POST .../sales/import-csv` |
| **Inventory** | `GET .../ingredients`, `POST .../ingredients`, `PUT .../ingredients/{ing_id}`, `POST .../ingredients/{ing_id}/adjust`, `DELETE .../ingredients/{ing_id}`, `GET .../inventory-transactions` |
| **Recipes** | `GET .../recipes`, `POST .../recipes`, `DELETE .../recipes/{recipe_id}` |
| **ML Forecast** | `GET .../forecast`, `POST .../forecast`, `GET /api/ml/metrics` |
| **Food Waste** | `GET .../waste`, `POST .../waste`, `DELETE .../waste/{waste_id}`, `GET .../waste/analytics`, `GET .../waste/risk-analysis` |
| **Dashboard & Reports** | `GET .../dashboard`, `GET .../reports/summary`, `GET .../reports/export?report_type=sales\|waste\|inventory\|predictions` |

---

## 9. Installation & Local Development

### Prerequisites
- Python 3.11+ (tested on 3.13)
- Node.js 20+ and npm
- PostgreSQL running with database `foodsaver_db`

### 1. Configure Environment
```powershell
copy backend\.env.example backend\.env
# Edit backend/.env with your PostgreSQL password and a strong JWT_SECRET_KEY
```

### 2. Backend Setup & ML Training
```powershell
python -m venv backend\venv
backend\venv\Scripts\python.exe -m pip install -r backend\requirements.txt

# Initialize tables & optional sample restaurant data
backend\venv\Scripts\python.exe database\seed.py
backend\venv\Scripts\python.exe database\migrate_v2.py

# (If ml/models/food_demand_model.pkl is not yet present locally)
# Place train.csv and meal_info.csv in ml/datasets/raw/ and run:
backend\venv\Scripts\python.exe ml\scripts\01_eda_and_prepare.py
backend\venv\Scripts\python.exe ml\scripts\02_train_model.py
```

### 3. Start Backend & Frontend
```powershell
# Terminal 1 — Backend
cd backend
.\venv\Scripts\uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

# Terminal 2 — Frontend
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` (API docs at `http://127.0.0.1:8000/docs`).

### 4. Run Integration Tests
```powershell
backend\venv\Scripts\python.exe backend\tests\test_integration.py
```

---

## 10. Deployment Notes

1. **PostgreSQL:** Provision a managed PostgreSQL instance and configure `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, and `DB_PASSWORD`.
2. **Backend:** Deploy FastAPI with `APP_ENV=production`, `DEBUG=False`, a strong `JWT_SECRET_KEY`, and `CORS_ORIGINS` set to your frontend origin. Start with `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
3. **Frontend:** Run `npm run build` in `frontend/` and deploy `frontend/dist/` to your static host, routing `/api` requests to the backend URL.

---

## 11. Known Limitations & Future Enhancements

- **Known Limitations:**
  - The pre-trained `RandomForestRegressor` is trained on a public weekly meal-demand dataset scaled to daily portions, then adapted to each restaurant's recent sales and same-weekday history; accuracy on brand-new dishes improves as real daily sales accumulate.
  - Food waste risk classification currently uses transparent rule-based thresholds rather than a separate supervised classifier until sufficient restaurant-specific labelled waste logs are collected.
  - High MAPE (`61.21%`) on the raw test set reflects large variance on low-volume items in the public dataset.
- **Future Enhancements:**
  - Per-restaurant model fine-tuning / retraining scheduler as local sales history grows.
  - Automated supplier purchase order generation and email/webhook alerts for low-stock and near-expiry ingredients.
  - Multi-location franchise aggregation and role-based staff permissions (manager vs. chef vs. owner).
