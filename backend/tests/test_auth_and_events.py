"""US-01 / BR-10: organiser auth and event validation."""

from datetime import timedelta

from conftest import create_published_event, event_payload, login
from app.models import utcnow


def test_health(client):
    assert client.get("/health").json()["status"] == "ok"


def test_frontend_loads(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "GuildOps" in response.text


def test_login_rejects_wrong_password(client):
    response = client.post(
        "/api/auth/login",
        json={"email": "organiser@test.local", "password": "wrong"},
    )
    assert response.status_code == 401


def test_create_event_requires_organiser(client, volunteer_headers):
    assert client.post("/api/events", json=event_payload()).status_code == 401
    assert client.post("/api/events", json=event_payload(), headers=volunteer_headers).status_code == 403


def test_create_and_publish_event_appears_publicly(client, organiser_headers):
    event = create_published_event(client, organiser_headers)
    public = client.get("/api/events").json()
    assert [e["id"] for e in public] == [event["id"]]
    assert public[0]["seats_left"] == 2


def test_draft_event_not_public(client, organiser_headers):
    client.post("/api/events", json=event_payload(), headers=organiser_headers)
    assert client.get("/api/events").json() == []


def test_capacity_must_be_positive(client, organiser_headers):
    response = client.post("/api/events", json=event_payload(capacity=0), headers=organiser_headers)
    assert response.status_code == 422


def test_end_must_be_after_start(client, organiser_headers):
    now = utcnow()
    response = client.post(
        "/api/events",
        json=event_payload(
            starts_at=(now + timedelta(days=1)).isoformat(),
            ends_at=(now + timedelta(days=1)).isoformat(),
        ),
        headers=organiser_headers,
    )
    assert response.status_code == 422


def test_cannot_publish_past_event(client, organiser_headers):
    now = utcnow()
    response = client.post(
        "/api/events",
        json=event_payload(
            starts_at=(now - timedelta(hours=2)).isoformat(),
            ends_at=(now - timedelta(hours=1)).isoformat(),
        ),
        headers=organiser_headers,
    )
    assert response.status_code == 201
    publish = client.post(f"/api/events/{response.json()['id']}/publish", headers=organiser_headers)
    assert publish.status_code == 422


def test_cancelled_event_cannot_be_published(client, organiser_headers):
    event = create_published_event(client, organiser_headers)
    client.post(f"/api/events/{event['id']}/cancel", headers=organiser_headers)
    response = client.post(f"/api/events/{event['id']}/publish", headers=organiser_headers)
    assert response.status_code == 409


def test_me_endpoint(client, organiser_headers):
    me = client.get("/api/auth/me", headers=organiser_headers).json()
    assert me["role"] == "organiser"
