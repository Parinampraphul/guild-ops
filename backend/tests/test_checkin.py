"""US-04 / BR-04, BR-05, BR-06: QR + manual check-in, idempotency, rejections."""

from conftest import create_published_event, register


def test_qr_checkin_and_idempotent_second_scan(client, organiser_headers, volunteer_headers):
    event = create_published_event(client, organiser_headers, capacity=2)
    reg = register(client, event["id"], "Asha", "asha@example.com").json()

    first = client.post("/api/check-in", json={"qr_token": reg["qr_token"]}, headers=volunteer_headers)
    assert first.status_code == 200
    assert first.json()["status"] == "checked_in"

    second = client.post("/api/check-in", json={"qr_token": reg["qr_token"]}, headers=volunteer_headers)
    assert second.status_code == 200
    assert second.json()["status"] == "already_checked_in"
    assert second.json()["checked_in_at"] == first.json()["checked_in_at"]


def test_manual_checkin_by_registration_id(client, organiser_headers, volunteer_headers):
    event = create_published_event(client, organiser_headers)
    reg = register(client, event["id"], "Asha", "asha@example.com").json()
    response = client.post(
        "/api/check-in", json={"registration_id": reg["id"]}, headers=volunteer_headers
    )
    assert response.json()["status"] == "checked_in"
    assert response.json()["method"] == "manual"


def test_checkin_requires_staff(client, organiser_headers):
    event = create_published_event(client, organiser_headers)
    reg = register(client, event["id"], "Asha", "asha@example.com").json()
    assert client.post("/api/check-in", json={"qr_token": reg["qr_token"]}).status_code == 401


def test_waitlisted_cannot_check_in(client, organiser_headers, volunteer_headers):
    event = create_published_event(client, organiser_headers, capacity=1)
    register(client, event["id"], "First", "first@example.com")
    waitlisted = register(client, event["id"], "Second", "second@example.com").json()
    response = client.post(
        "/api/check-in", json={"registration_id": waitlisted["id"]}, headers=volunteer_headers
    )
    assert response.status_code == 409
    assert "Waitlisted" in response.json()["detail"]


def test_cancelled_cannot_check_in(client, organiser_headers, volunteer_headers):
    event = create_published_event(client, organiser_headers)
    reg = register(client, event["id"], "Asha", "asha@example.com").json()
    client.delete(f"/api/registrations/{reg['id']}?email=asha@example.com")
    # QR token is invalidated on cancellation.
    by_qr = client.post("/api/check-in", json={"qr_token": reg["qr_token"]}, headers=volunteer_headers)
    assert by_qr.status_code == 404
    by_id = client.post("/api/check-in", json={"registration_id": reg["id"]}, headers=volunteer_headers)
    assert by_id.status_code == 409
    assert "cancelled" in by_id.json()["detail"]


def test_pending_approval_cannot_check_in(client, organiser_headers, volunteer_headers):
    event = create_published_event(client, organiser_headers, approval_required=True)
    reg = register(client, event["id"], "Asha", "asha@example.com").json()
    response = client.post(
        "/api/check-in", json={"registration_id": reg["id"]}, headers=volunteer_headers
    )
    assert response.status_code == 409
    assert "pending" in response.json()["detail"]


def test_unknown_qr_token_rejected(client, volunteer_headers):
    response = client.post("/api/check-in", json={"qr_token": "not-a-real-token"}, headers=volunteer_headers)
    assert response.status_code == 404
