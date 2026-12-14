
import os

os.environ["DATABASE_PATH"] = "test_arena.db"

import pytest
import app as arena
import pricing


@pytest.fixture
def client():
    arena.init_db()
    return arena.app.test_client()


def login(client, email, password):
    return client.post(
        "/api/auth/login",
        json={"email": email, "password": password}
    )


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.get_json()["status"] == "ok"


def test_quote_weekday_morning():
    assert pricing.quote(400, "2026-12-14", 7, 1)["total"] == 472


def test_peak_hour():
    assert pricing.is_peak(18) is True


def test_closing_hour():
    assert pricing.check_slot(21, 1) is None


def test_gst_rounding():
    result = pricing.quote(375, "2026-12-14", 10, 1)
    assert result["gst"] == 68


def test_weekend_peak_quote():
    result = pricing.quote(1200, "2026-12-12", 18, 2)
    assert result["subtotal"] == 3200
    assert result["total"] == 3776


def test_invalid_booking_hours():
    assert pricing.check_slot(10, 4) is not None


def test_courts(client):
    response = client.get("/api/courts")
    assert response.status_code == 200
    assert response.get_json()["count"] == 5


def test_court_not_found(client):
    response = client.get("/api/courts/6")
    assert response.status_code == 404


def test_invalid_date(client):
    response = client.get(
        "/api/courts/1/slots?date=2026-02-30"
    )
    assert response.status_code == 400


def test_login_required(client):
    response = client.get("/api/auth/me")
    assert response.status_code == 401


def test_quote_api(client):
    response = client.get(
        "/api/quote?court_id=1&date=2026-12-12"
        "&start_hour=18&hours=2"
    )
    assert response.status_code == 200
    assert response.get_json()["total"] == 3776
