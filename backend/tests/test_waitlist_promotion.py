"""US-03 / BR-03: automatic waitlist promotion in order, with audit trail."""

from conftest import create_published_event, register


def _fill(client, event_id, count):
    return [
        register(client, event_id, f"Person {i}", f"person{i}@example.com").json()
        for i in range(count)
    ]


def test_earliest_waitlisted_promoted_on_cancel(client, organiser_headers):
    event = create_published_event(client, organiser_headers, capacity=1)
    confirmed, wait1, wait2 = _fill(client, event["id"], 3)
    assert wait1["waitlist_position"] == 1 and wait2["waitlist_position"] == 2

    client.delete(f"/api/registrations/{confirmed['id']}?email=person0@example.com")

    registrations = client.get(
        f"/api/events/{event['id']}/registrations", headers=organiser_headers
    ).json()
    by_email = {r["attendee_email"]: r for r in registrations}
    assert by_email["person1@example.com"]["status"] == "confirmed"
    assert by_email["person2@example.com"]["status"] == "waitlisted"

    detail = client.get(f"/api/events/{event['id']}").json()
    assert detail["confirmed_count"] == 1  # capacity still respected


def test_promotion_recorded_in_audit_log(client, organiser_headers):
    event = create_published_event(client, organiser_headers, capacity=1)
    confirmed, _waitlisted = _fill(client, event["id"], 2)
    client.delete(f"/api/registrations/{confirmed['id']}?email=person0@example.com")

    audit = client.get("/api/audit-log", headers=organiser_headers).json()
    actions = [entry["action"] for entry in audit]
    assert "waitlist_promoted" in actions
    assert "registration_cancelled" in actions
    assert "registration_created" in actions


def test_cancelling_waitlisted_does_not_promote(client, organiser_headers):
    event = create_published_event(client, organiser_headers, capacity=1)
    _confirmed, wait1, wait2 = _fill(client, event["id"], 3)
    client.delete(f"/api/registrations/{wait1['id']}?email=person1@example.com")
    registrations = client.get(
        f"/api/events/{event['id']}/registrations", headers=organiser_headers
    ).json()
    by_email = {r["attendee_email"]: r for r in registrations}
    assert by_email["person2@example.com"]["status"] == "waitlisted"
    assert by_email["person0@example.com"]["status"] == "confirmed"
