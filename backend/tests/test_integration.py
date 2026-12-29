"""Phase 7: End-to-End Integration Test Suite for FoodSaver AI."""

import sys
import uuid
from datetime import date, timedelta
from pathlib import Path

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db.database import SessionLocal
from app.main import app
from app.models import User


def run_integration_tests() -> None:
    client = TestClient(app)
    unique = uuid.uuid4().hex[:8]
    test_email = f"integration_{unique}@foodsaver.ai"

    # 1. Health & Unauthorized check
    assert client.get("/health").status_code == 200
    assert client.get("/api/restaurants").status_code == 401

    # 2. Register & Login
    reg = client.post(
        "/api/auth/register",
        json={"full_name": "Test Owner", "email": test_email, "password": "TestPassword123"},
    )
    assert reg.status_code == 201, reg.text
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200 and me.json()["email"] == test_email

    # 3. Demo user isolation check (test user must NOT see demo user's restaurants)
    own_rests = client.get("/api/restaurants", headers=headers).json()
    assert own_rests == []

    # 4. Create Restaurant
    r_res = client.post(
        "/api/restaurants",
        json={"name": "Test Bistro", "cuisine_type": "Fusion", "location": "Test City"},
        headers=headers,
    )
    assert r_res.status_code == 201, r_res.text
    rid = r_res.json()["id"]

    # 5. Menu Item
    m_res = client.post(
        f"/api/restaurants/{rid}/menu",
        json={"name": "Test Biryani", "category": "Rice Bowl", "selling_price": 12.0, "cost_price": 5.0},
        headers=headers,
    )
    assert m_res.status_code == 201, m_res.text
    mid = m_res.json()["id"]

    # 6. Historical Sales (3 days)
    today = date.today()
    for d_offset, qty in [(3, 40), (2, 45), (1, 50)]:
        s_res = client.post(
            f"/api/restaurants/{rid}/sales",
            json={"menu_item_id": mid, "sale_date": (today - timedelta(days=d_offset)).isoformat(), "quantity_sold": qty},
            headers=headers,
        )
        assert s_res.status_code == 201, s_res.text

    # 7. Ingredient & Stock Adjustment
    ing_res = client.post(
        f"/api/restaurants/{rid}/ingredients",
        json={"name": "Test Rice", "unit": "kg", "current_stock": 2.0, "reorder_level": 5.0},
        headers=headers,
    )
    assert ing_res.status_code == 201, ing_res.text
    ing_id = ing_res.json()["id"]
    assert ing_res.json()["is_low_stock"] is True

    # 8. Recipe
    rec_res = client.post(
        f"/api/restaurants/{rid}/recipes",
        json={"menu_item_id": mid, "ingredient_id": ing_id, "quantity_required": 0.2},
        headers=headers,
    )
    assert rec_res.status_code == 201, rec_res.text

    # 9. ML Demand Forecast & Smart Ingredient Recommendation
    fc_res = client.post(f"/api/restaurants/{rid}/forecast", json={}, headers=headers)
    assert fc_res.status_code == 200, fc_res.text
    fc = fc_res.json()
    assert len(fc["predictions"]) == 1
    assert fc["predictions"][0]["predicted_quantity"] > 0
    assert len(fc["ingredient_recommendations"]) == 1
    assert fc["ingredient_recommendations"][0]["status"] == "Order Needed"

    # 10. Food Waste & Risk Analysis
    w_res = client.post(
        f"/api/restaurants/{rid}/waste",
        json={
            "menu_item_id": mid,
            "waste_date": today.isoformat(),
            "quantity_wasted": 5,
            "planned_quantity": 50,
            "reason": "Over-preparation",
            "is_simulated": False,
        },
        headers=headers,
    )
    assert w_res.status_code == 201, w_res.text

    risk_res = client.get(f"/api/restaurants/{rid}/waste/risk-analysis", headers=headers)
    assert risk_res.status_code == 200
    assert risk_res.json()[0]["risk_level"] == "Medium"

    # 11. Dashboard & CSV Export
    dash_res = client.get(f"/api/restaurants/{rid}/dashboard", headers=headers)
    assert dash_res.status_code == 200
    assert dash_res.json()["actual_waste_portions"] == 5

    csv_res = client.get(f"/api/restaurants/{rid}/reports/export?report_type=sales", headers=headers)
    assert csv_res.status_code == 200
    assert "Test Biryani" in csv_res.text

    # Cleanup test user (cascades all test rows)
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == test_email).first()
        if user:
            db.delete(user)
            db.commit()
    finally:
        db.close()

    print("ALL 11 INTEGRATION TEST GROUPS PASSED!")


if __name__ == "__main__":
    run_integration_tests()
