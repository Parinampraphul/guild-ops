# GuildOps — Functional Requirements Document (FRD)

## Roles

- **Organiser** — full access: events, approvals, KPIs, exports, audit log.
- **Volunteer** — door operations: check-in and attendance viewing.
- **Attendee / public** — view published events, register, cancel own registration (email-verified), download own .ics invite.

## Functional requirements

| ID | Requirement |
|---|---|
| FR-01 | Organiser/volunteer login with hashed passwords and signed expiring tokens (BR-10). |
| FR-02 | Organiser can create, edit, publish, and cancel events. Validation: capacity > 0, end after start, no publishing events starting in the past, capacity cannot drop below confirmed count. |
| FR-03 | Public listing shows published events with capacity, confirmed/waitlisted counts, and seats left. |
| FR-04 | Attendee RSVP: confirmed with QR pass if seats remain (BR-01), else waitlisted with position (BR-02), else pending if the event requires approval. |
| FR-05 | Duplicate active registration per event + email returns a clear 409 (BR-09), enforced in the app and by a partial unique index. |
| FR-06 | Cancelling a confirmed registration automatically promotes the earliest waitlisted attendee (BR-03) and records audit + notification rows (BR-08). |
| FR-07 | Organiser can approve/reject pending registrations; approval when full waitlists instead of overselling. |
| FR-08 | QR token is generated at confirmation, returned once, stored only as a SHA-256 hash; rendered as SVG. |
| FR-09 | Check-in by QR token or manual registration id; idempotent (BR-05); rejects cancelled/waitlisted/pending/rejected (BR-04, BR-06). |
| FR-10 | Attendance list per event and CSV export. |
| FR-11 | KPI endpoint: registered, confirmed, waitlisted, pending, cancelled, attended, no-shows, conversion, no-show rate, waitlist promotion rate. |
| FR-12 | Certificate-eligible list = confirmed attendees with recorded attendance (BR-07). |
| FR-13 | Confirmation/promotion/waitlist/rejection notifications written to an outbox table; emailed via SMTP when configured, console-logged otherwise. |
| FR-14 | .ics calendar invite download for a registration (owner email or organiser). |
| FR-15 | Organiser audit-log viewer over all status changes (BR-08). |

## Non-functional requirements

- Capacity check and insert run in one transaction with the event row locked (`SELECT … FOR UPDATE` on PostgreSQL).
- No secrets in the repo; configuration via environment variables (`.env.example`).
- Single-page frontend, no build step, served by the API.
- Automated tests mapped to acceptance criteria run in CI on every push/PR.
