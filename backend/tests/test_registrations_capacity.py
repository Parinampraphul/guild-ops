"""US-02 / BR-01, BR-02, BR-09: capacity, waitlist, duplicates, approval."""

from conftest import create_published_event, register


def test_registration_confirmed_with_qr_pass(client, organiser_headers):
    event = create_published_event(client, organiser_headers, capacity=2)
    response = register(client, event["id"], "Asha", "asha@example.com")
    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "confirmed"
    assert body["qr_token"]
    assert "<svg" in body["qr_svg"]


def test_capacity_never_exceeded_and_waitlist_positions(client, organiser_headers):
    event = create_published_event(client, organiser_headers, capacity=2)
    results = [
        register(client, event["id"], f"Person {i}", f"person{i}@example.com").json()
        for i in range(5)
    ]
    assert [r["status"] for r in results] == [
        "confirmed", "confirmed", "waitlisted", "waitlisted", "waitlisted",
    ]
    assert [r["waitlist_position"] for r in results[2:]] == [1, 2, 3]
    detail = client.get(f"/api/events/{event['id']}").json()
    assert detail["confirmed_count"] == 2
    assert detail["seats_left"] == 0


def test_duplicate_active_registration_prevented(client, organiser_headers):
    event = create_published_event(client, organiser_headers)
    assert register(client, event["id"], "Asha", "asha@example.com").status_code == 201
    duplicate = register(client, event["id"], "Asha Again", "ASHA@example.com")
    assert duplicate.status_code == 409
    assert "Already registered" in duplicate.json()["detail"]


def test_can_reregister_after_cancelling(client, organiser_headers):
    event = create_published_event(client, organiser_headers)
    reg = register(client, event["id"], "Asha", "asha@example.com").json()
    cancel = client.delete(f"/api/registrations/{reg['id']}?email=asha@example.com")
    assert cancel.status_code == 200
    again = register(client, event["id"], "Asha", "asha@example.com")
    assert again.status_code == 201
    assert again.json()["status"] == "confirmed"


def test_registration_closed_for_draft_event(client, organiser_headers):
    from conftest import event_payload
    draft = client.post("/api/events", json=event_payload(), headers=organiser_headers).json()
    response = register(client, draft["id"], "Asha", "asha@example.com")
    assert response.status_code == 409


def test_approval_mode_flow(client, organiser_headers):
    event = create_published_event(client, organiser_headers, capacity=1, approval_required=True)
    first = register(client, event["id"], "First", "first@example.com").json()
    second = register(client, event["id"], "Second", "second@example.com").json()
    assert first["status"] == second["status"] == "pending_approval"

    approved = client.post(f"/api/registrations/{first['id']}/approve", headers=organiser_headers)
    assert approved.json()["status"] == "confirmed"
    assert approved.json()["qr_token"]

    # Capacity now full: approving the second waitlists them instead of overselling.
    approved_second = client.post(f"/api/registrations/{second['id']}/approve", headers=organiser_headers)
    assert approved_second.json()["status"] == "waitlisted"
    assert approved_second.json()["waitlist_position"] == 1


def test_reject_pending_registration(client, organiser_headers):
    event = create_published_event(client, organiser_headers, approval_required=True)
    reg = register(client, event["id"], "Nope", "nope@example.com").json()
    rejected = client.post(f"/api/registrations/{reg['id']}/reject", headers=organiser_headers)
    assert rejected.json()["status"] == "rejected"


def test_cancel_requires_owner_email_or_organiser(client, organiser_headers):
    event = create_published_event(client, organiser_headers)
    reg = register(client, event["id"], "Asha", "asha@example.com").json()
    assert client.delete(f"/api/registrations/{reg['id']}").status_code == 403
    assert client.delete(f"/api/registrations/{reg['id']}?email=other@example.com").status_code == 403
