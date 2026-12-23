# GuildOps — Requirements Traceability Matrix

Business requirement → user story → API → automated test → status.

| Rule | Story | API | Test | Status |
|---|---|---|---|---|
| BR-01 Capacity never exceeded | US-02 | `POST /api/events/{id}/registrations` | `test_capacity_never_exceeded_and_waitlist_positions`, `test_approval_mode_flow` | Done |
| BR-02 Waitlist in order with position | US-02 | `POST /api/events/{id}/registrations` | `test_capacity_never_exceeded_and_waitlist_positions` | Done |
| BR-03 Automatic promotion on cancel | US-03 | `DELETE /api/registrations/{id}` | `test_earliest_waitlisted_promoted_on_cancel` | Done |
| BR-04 Cancelled cannot check in | US-04 | `POST /api/check-in` | `test_cancelled_cannot_check_in` | Done |
| BR-05 QR single-use / idempotent | US-04 | `POST /api/check-in` | `test_qr_checkin_and_idempotent_second_scan` | Done |
| BR-06 Confirmed-only check-in | US-04 | `POST /api/check-in` | `test_waitlisted_cannot_check_in`, `test_pending_approval_cannot_check_in` | Done |
| BR-07 Certificate eligibility from attendance | US-07 | `GET /api/events/{id}/certificate-eligible` | `test_certificate_eligible_only_attended` | Done |
| BR-08 Audit log on status changes | US-03, US-05 | `GET /api/audit-log` | `test_promotion_recorded_in_audit_log` | Done |
| BR-09 Duplicate registration prevented | US-02 | `POST /api/events/{id}/registrations` | `test_duplicate_active_registration_prevented`, `test_can_reregister_after_cancelling` | Done |
| BR-10 Organiser auth for organiser actions | US-01 | `POST /api/auth/login`, all organiser endpoints | `test_create_event_requires_organiser`, `test_kpis_require_organiser`, `test_checkin_requires_staff` | Done |
| Event validation (capacity, times, publish) | US-01 | `POST /api/events`, `POST /api/events/{id}/publish` | `test_capacity_must_be_positive`, `test_end_must_be_after_start`, `test_cannot_publish_past_event` | Done |
| KPI accuracy | US-05 | `GET /api/events/{id}/kpis` | `test_kpi_numbers_match_records` | Done |
| CSV attendance export | US-05 | `GET /api/events/{id}/export.csv` | `test_attendance_list_and_csv_export` | Done |
| .ics calendar invite | US-02 | `GET /api/registrations/{id}/calendar.ics` | `test_calendar_ics_generation` | Done |
