"""US-05 / BR-07, BR-08: KPI accuracy, certificate eligibility, CSV, .ics."""

from conftest import create_published_event, register


def _scenario(client, organiser_headers, volunteer_headers):
    """Capacity 3; 5 RSVPs (3 confirmed, 2 waitlisted); 2 of 3 confirmed attend."""
    event = create_published_event(client, organiser_headers, capacity=3)
    regs = [
        register(client, event["id"], f"Person {i}", f"person{i}@example.com").json()
        for i in range(5)
    ]
    for reg in regs[:2]:
        client.post("/api/check-in", json={"qr_token": reg["qr_token"]}, headers=volunteer_headers)
    return event, regs


def test_kpi_numbers_match_records(client, organiser_headers, volunteer_headers):
    event, _regs = _scenario(client, organiser_headers, volunteer_headers)
    kpis = client.get(f"/api/events/{event['id']}/kpis", headers=organiser_headers).json()
    assert kpis["registered"] == 5
    assert kpis["confirmed"] == 3
    assert kpis["waitlisted"] == 2
    assert kpis["attended"] == 2
    assert kpis["no_shows"] == 1
    assert kpis["conversion_rate"] == round(2 / 3, 4)
    assert kpis["no_show_rate"] == round(1 / 3, 4)


def test_certificate_eligible_only_attended(client, organiser_headers, volunteer_headers):
    event, _regs = _scenario(client, organiser_headers, volunteer_headers)
    eligible = client.get(
        f"/api/events/{event['id']}/certificate-eligible", headers=organiser_headers
    ).json()
    assert {e["attendee_email"] for e in eligible} == {"person0@example.com", "person1@example.com"}


def test_attendance_list_and_csv_export(client, organiser_headers, volunteer_headers):
    event, _regs = _scenario(client, organiser_headers, volunteer_headers)
    attendance = client.get(f"/api/events/{event['id']}/attendance", headers=organiser_headers).json()
    assert len(attendance) == 5
    assert sum(1 for a in attendance if a["checked_in"]) == 2

    csv_response = client.get(f"/api/events/{event['id']}/export.csv", headers=organiser_headers)
    assert csv_response.status_code == 200
    assert csv_response.headers["content-type"].startswith("text/csv")
    lines = csv_response.text.strip().splitlines()
    assert lines[0].startswith("registration_id,attendee_name")
    assert len(lines) == 6  # header + 5 registrations


def test_calendar_ics_generation(client, organiser_headers):
    event = create_published_event(client, organiser_headers)
    reg = register(client, event["id"], "Asha", "asha@example.com").json()
    response = client.get(f"/api/registrations/{reg['id']}/calendar.ics?email=asha@example.com")
    assert response.status_code == 200
    assert "BEGIN:VCALENDAR" in response.text
    assert "SUMMARY:Kafka Meetup Hyderabad" in response.text
    # Someone else's email cannot fetch the invite.
    assert client.get(f"/api/registrations/{reg['id']}/calendar.ics?email=other@example.com").status_code == 403


def test_kpis_require_organiser(client, organiser_headers, volunteer_headers):
    event, _regs = _scenario(client, organiser_headers, volunteer_headers)
    assert client.get(f"/api/events/{event['id']}/kpis").status_code == 401
    assert client.get(f"/api/events/{event['id']}/kpis", headers=volunteer_headers).status_code == 403
