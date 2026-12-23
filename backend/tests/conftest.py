import os
import sys
import tempfile
from datetime import timedelta
from pathlib import Path

# Isolated test database, set before importing the app.
_tmp = tempfile.mkdtemp(prefix="guildops-tests-")
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"
os.environ["SECRET_KEY"] = "test-secret"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.database import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import User, utcnow  # noqa: E402
from app.security import hash_password  # noqa: E402


@pytest.fixture()
def client():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    db.add_all([
        User(name="Organiser", email="organiser@test.local",
             password_hash=hash_password("organiser-pass"), role="organiser"),
        User(name="Volunteer", email="volunteer@test.local",
             password_hash=hash_password("volunteer-pass"), role="volunteer"),
    ])
    db.commit()
    db.close()
    with TestClient(app) as test_client:
        yield test_client


def login(client, email="organiser@test.local", password="organiser-pass"):
    response = client.post("/api/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture()
def organiser_headers(client):
    return login(client)


@pytest.fixture()
def volunteer_headers(client):
    return login(client, "volunteer@test.local", "volunteer-pass")


def event_payload(**overrides):
    now = utcnow()
    payload = {
        "title": "Kafka Meetup Hyderabad",
        "description": "Hands-on session",
        "topic": "Apache Kafka",
        "venue": "Hyderabad",
        "starts_at": (now + timedelta(days=7)).isoformat(),
        "ends_at": (now + timedelta(days=7, hours=3)).isoformat(),
        "capacity": 2,
        "approval_required": False,
    }
    payload.update(overrides)
    return payload


def create_published_event(client, headers, **overrides):
    response = client.post("/api/events", json=event_payload(**overrides), headers=headers)
    assert response.status_code == 201, response.text
    event = response.json()
    response = client.post(f"/api/events/{event['id']}/publish", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def register(client, event_id, name, email):
    return client.post(
        f"/api/events/{event_id}/registrations",
        json={"attendee_name": name, "attendee_email": email},
    )
