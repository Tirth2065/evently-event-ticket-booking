from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models import User
from app.security import hash_password


@pytest.fixture
def client():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override_get_db():
        session = TestingSession()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    app.state.testing_session_factory = TestingSession
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)


def register(client, email="guest@example.com"):
    return client.post("/api/auth/register", json={"email": email, "password": "CorrectHorse9!"})


def login(client, email="guest@example.com", password="CorrectHorse9!"):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def auth(client, email="guest@example.com", password="CorrectHorse9!"):
    token = login(client, email, password).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def event_payload(**changes):
    payload = {"code": "NIGHT-1", "name": "Night Festival", "venue": "Riverside", "category": "music",
               "starts_at": (datetime.now(timezone.utc) + timedelta(days=5)).isoformat(),
               "ticket_price": 40, "seats_available": 12}
    payload.update(changes)
    return payload


def test_registration_login_and_protected_route(client):
    assert client.get("/api/bookings/me").status_code == 401
    created = register(client)
    assert created.status_code == 201
    assert "password" not in created.json()
    assert login(client).status_code == 200
    assert client.get("/api/bookings/me", headers=auth(client)).json() == []


def test_duplicate_registration_and_invalid_password_are_rejected(client):
    assert register(client).status_code == 201
    assert register(client).status_code == 409
    assert client.post("/api/auth/register", json={"email": "x@example.com", "password": "short"}).status_code == 422


def test_user_can_search_and_book_but_cannot_manage_events(client):
    register(client)
    headers = auth(client)
    assert client.post("/api/events", json=event_payload(), headers=headers).status_code == 403
    assert client.post("/api/events", json=event_payload()).status_code == 401


def test_admin_event_management_search_booking_and_cancellation(client, monkeypatch):
    monkeypatch.setenv("ADMIN_EMAIL", "admin@example.com")
    monkeypatch.setenv("ADMIN_PASSWORD", "AdminPassword9!")
    # The app's explicit bootstrap function creates the administrator in this test database.
    from app.main import bootstrap_admin
    bootstrap_admin(client.app.state.testing_session_factory)
    admin_headers = auth(client, "admin@example.com", "AdminPassword9!")
    response = client.post("/api/events", json=event_payload(), headers=admin_headers)
    assert response.status_code == 201
    event_id = response.json()["id"]
    assert client.post("/api/events", json=event_payload(code="night-1"), headers=admin_headers).status_code == 409
    assert client.post(f"/api/events/{event_id}/add-seats", json={"seats": 3}, headers=admin_headers).json()["seats_available"] == 15
    assert client.get("/api/events/search?q=festival").json()[0]["id"] == event_id

    register(client)
    guest_headers = auth(client)
    booked = client.post(f"/api/events/{event_id}/book", json={"tickets": 2}, headers=guest_headers)
    assert booked.status_code == 201
    assert booked.json()["total_price"] == 80
    assert client.get("/api/bookings/me", headers=guest_headers).json()[0]["tickets"] == 2
    assert client.post(f"/api/bookings/{booked.json()['id']}/cancel", headers=guest_headers).json()["status"] == "cancelled"
    assert client.get("/api/events", headers=guest_headers).json()[0]["seats_available"] == 15


def test_search_supports_date_and_price_ranges(client, monkeypatch):
    monkeypatch.setenv("ADMIN_EMAIL", "admin@example.com")
    monkeypatch.setenv("ADMIN_PASSWORD", "AdminPassword9!")
    from app.main import bootstrap_admin
    bootstrap_admin(client.app.state.testing_session_factory)
    headers = auth(client, "admin@example.com", "AdminPassword9!")
    first = event_payload(code="LOW", ticket_price=20)
    second = event_payload(code="HIGH", name="Evening Theatre", category="theatre", ticket_price=90,
                           starts_at=(datetime.now(timezone.utc) + timedelta(days=12)).isoformat())
    assert client.post("/api/events", json=first, headers=headers).status_code == 201
    assert client.post("/api/events", json=second, headers=headers).status_code == 201
    results = client.get("/api/events/search?min_price=50&max_price=100&q=theatre")
    assert [event["code"] for event in results.json()] == ["HIGH"]
    assert client.get("/api/events/search?min_price=100&max_price=10").status_code == 422


def test_login_rejects_wrong_password_and_tampered_token(client):
    register(client)
    assert client.post("/api/auth/login", json={"email": "guest@example.com", "password": "WrongPassword9!"}).status_code == 401
    token = login(client).json()["access_token"]
    assert client.get("/api/bookings/me", headers={"Authorization": f"Bearer {token}tampered"}).status_code == 401


@pytest.mark.parametrize("tickets", [True, 1.5, "2", 0])
def test_api_rejects_non_integer_or_zero_ticket_counts_without_inventory_change(client, tickets, monkeypatch):
    from app.main import bootstrap_admin
    monkeypatch.setenv("ADMIN_EMAIL", "admin@example.com")
    monkeypatch.setenv("ADMIN_PASSWORD", "AdminPassword9!")
    bootstrap_admin(client.app.state.testing_session_factory)
    admin_headers = auth(client, "admin@example.com", "AdminPassword9!")
    event = client.post("/api/events", json=event_payload(), headers=admin_headers).json()
    register(client)
    response = client.post(f"/api/events/{event['id']}/book", json={"tickets": tickets}, headers=auth(client))
    assert response.status_code == 422
    assert client.get("/api/events").json()[0]["seats_available"] == 12


def test_admin_bootstrap_cannot_escalate_an_account_with_a_different_password(client, monkeypatch):
    from app.main import bootstrap_admin
    factory = client.app.state.testing_session_factory
    session = factory()
    session.add(User(email="admin@example.com", password_hash=hash_password("AttackerPassword9!"), role="user"))
    session.commit()
    session.close()
    monkeypatch.setenv("ADMIN_EMAIL", "admin@example.com")
    monkeypatch.setenv("ADMIN_PASSWORD", "ExpectedAdminPass9!")
    with pytest.raises(RuntimeError, match="different password"):
        bootstrap_admin(factory)
    session = factory()
    assert session.query(User).filter_by(email="admin@example.com").one().role == "user"
    session.close()
