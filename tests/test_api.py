import pytest

from unittest.mock import patch

from fastapi.testclient import TestClient

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database import Base, get_db
from app.models import Customer, SupportTicket


@pytest.fixture
def client(monkeypatch):

    # Test credentials only

    monkeypatch.setenv(
        "SUPPORT_ADMIN_USERNAME",
        "testadmin"
    )

    monkeypatch.setenv(
        "SUPPORT_ADMIN_PASSWORD",
        "testpassword123"
    )

    # Isolated in-memory database

    engine = create_engine(
        "sqlite://",
        connect_args={
            "check_same_thread": False
        },
        poolclass=StaticPool
    )

    Base.metadata.create_all(bind=engine)

    TestingSession = sessionmaker(
        bind=engine
    )

    session = TestingSession()

    session.add(
        Customer(
            id=1,
            name="Test Customer",
            email="test@example.com"
        )
    )

    session.commit()
    session.close()

    def override_get_db():

        db = TestingSession()

        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = (
        override_get_db
    )

    try:

        with patch("app.main.init_db"):

            with TestClient(app) as test_client:

                yield test_client

    finally:

        app.dependency_overrides.clear()

        engine.dispose()


@pytest.fixture
def admin_auth():

    return (
        "testadmin",
        "testpassword123"
    )


# Homepage test

def test_homepage(client):

    response = client.get("/")

    assert response.status_code == 200
    assert "text/html" in response.headers[
        "content-type"
    ]


# Application information

def test_application_info(client):

    response = client.get("/api/info")

    assert response.status_code == 200
    assert response.json()["status"] == "running"


# Customer chat

def test_chat_greeting(client):

    response = client.post(
        "/api/chat",
        json={"message": "Hello"}
    )

    assert response.status_code == 200
    assert response.json()["action"] == "answer"


# Input validation

def test_empty_message(client):

    response = client.post(
        "/api/chat",
        json={"message": ""}
    )

    assert response.status_code == 422


def test_missing_message(client):

    response = client.post(
        "/api/chat",
        json={}
    )

    assert response.status_code == 422


def test_message_length_limit(client):

    response = client.post(
        "/api/chat",
        json={"message": "a" * 2001}
    )

    assert response.status_code == 422


# Human escalation

def test_chat_escalation(client):

    response = client.post(
        "/api/chat",
        json={"message": "I was charged twice"}
    )

    assert response.status_code == 200

    data = response.json()

    assert data["action"] == "escalate"
    assert data["ticket_id"] is not None
    assert data["sources"] == []


# Dashboard authentication

def test_dashboard_unauthorized(client):

    response = client.get("/dashboard")

    assert response.status_code == 401


def test_dashboard_wrong_password(client):

    response = client.get(
        "/dashboard",
        auth=("testadmin", "wrongpassword")
    )

    assert response.status_code == 401


def test_dashboard_authorized(client, admin_auth):

    response = client.get(
        "/dashboard",
        auth=admin_auth
    )

    assert response.status_code == 200


# Ticket API security

def test_tickets_unauthorized(client):

    response = client.get("/api/tickets")

    assert response.status_code == 401


def test_statistics_unauthorized(client):

    response = client.get("/api/tickets/stats")

    assert response.status_code == 401


def test_ticket_update_unauthorized(client):

    response = client.patch(
        "/api/tickets/1",
        json={"status": "resolved"}
    )

    assert response.status_code == 401


# Ticket management

def test_ticket_listing(client, admin_auth):

    client.post(
        "/api/chat",
        json={"message": "I was charged twice"}
    )

    response = client.get(
        "/api/tickets",
        auth=admin_auth
    )

    assert response.status_code == 200

    tickets = response.json()

    assert len(tickets) == 1
    assert tickets[0]["priority"] == "high"
    assert tickets[0]["status"] == "open"


def test_ticket_statistics(client, admin_auth):

    client.post(
        "/api/chat",
        json={"message": "I was charged twice"}
    )

    response = client.get(
        "/api/tickets/stats",
        auth=admin_auth
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 1
    assert data["open"] == 1
    assert data["high_priority"] == 1


def test_ticket_status_update(client, admin_auth):

    client.post(
        "/api/chat",
        json={"message": "I was charged twice"}
    )

    response = client.patch(
        "/api/tickets/1",
        auth=admin_auth,
        json={"status": "resolved"}
    )

    assert response.status_code == 200
    assert response.json()["status"] == "resolved"

    tickets = client.get(
        "/api/tickets",
        auth=admin_auth
    ).json()

    assert tickets[0]["status"] == "resolved"


def test_invalid_ticket_status(client, admin_auth):

    response = client.patch(
        "/api/tickets/1",
        auth=admin_auth,
        json={"status": "invalid"}
    )

    assert response.status_code == 422


def test_ticket_not_found(client, admin_auth):

    response = client.patch(
        "/api/tickets/99999",
        auth=admin_auth,
        json={"status": "resolved"}
    )

    assert response.status_code == 404


def test_missing_admin_configuration(
    client,
    admin_auth,
    monkeypatch
):

    monkeypatch.delenv(
        "SUPPORT_ADMIN_PASSWORD",
        raising=False
    )

    response = client.get(
        "/api/tickets",
        auth=admin_auth
    )

    assert response.status_code == 503