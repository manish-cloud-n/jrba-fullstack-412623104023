
import os
from uuid import uuid4

os.environ["DATABASE_PATH"] = "test_arena.db"

import pytest
import app as arena


@pytest.fixture
def client():
    arena.init_db()
    return arena.app.test_client()


def register(client):
    email = f"test_{uuid4().hex}@example.com"

    response = client.post("/api/auth/register", json={
        "name": "Test Customer",
        "email": email,
        "password": "Test@2026"
    })

    assert response.status_code == 201
    return email


def slot_available(client, court_id, date, hour):
    response = client.get(
        f"/api/courts/{court_id}/slots?date={date}"
    )
    assert response.status_code == 200

    slots = response.get_json()["slots"]

    return next(
        slot["available"]
        for slot in slots
        if slot["hour"] == hour
    )


def test_customer_booking_flow(client):
    email = register(client)

    response = client.get("/api/auth/me")
    assert response.status_code == 200
    assert response.get_json()["user"]["email"] == email

    court_id = 3
    date = "2026-12-16"
    hour = 10

    assert slot_available(client, court_id, date, hour)

    response = client.post("/api/bookings", json={
        "court_id": court_id,
        "date": date,
        "start_hour": hour,
        "hours": 1
    })

    assert response.status_code == 201
    booking_id = response.get_json()["id"]

    assert not slot_available(client, court_id, date, hour)

    response = client.get("/api/bookings/mine")
    assert response.status_code == 200

    bookings = response.get_json()["bookings"]
    assert any(b["id"] == booking_id for b in bookings)

    response = client.post(
        f"/api/bookings/{booking_id}/cancel"
    )
    assert response.status_code == 200

    assert slot_available(client, court_id, date, hour)

    response = client.post("/api/auth/logout")
    assert response.status_code == 200

    response = client.get("/api/bookings/mine")
    assert response.status_code == 401


def test_cannot_cancel_another_booking(client):
    register(client)

    response = client.post("/api/bookings", json={
        "court_id": 3,
        "date": "2026-12-17",
        "start_hour": 10,
        "hours": 1
    })

    assert response.status_code == 201
    booking_id = response.get_json()["id"]

    other_client = arena.app.test_client()
    register(other_client)

    response = other_client.post(
        f"/api/bookings/{booking_id}/cancel"
    )

    assert response.status_code == 403
    assert response.get_json()["error"] == "Not your booking"

    assert not slot_available(client, 3, "2026-12-17", 10)

    response = client.post(
        f"/api/bookings/{booking_id}/cancel"
    )
    assert response.status_code == 200
