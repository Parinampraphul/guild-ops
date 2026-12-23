# GuildOps — Architecture

A modular monolith: one FastAPI application, one PostgreSQL database (SQLite fallback for local dev/tests), and a single-page frontend served by the API. See ADR-001 for why.

```mermaid
flowchart TD
    Browser[Browser: single-page HTML/CSS/JS] --> API[FastAPI app]
    subgraph API
        Auth[auth router]
        Events[events router]
        Regs[registrations router]
        Dash[check-in / KPI / export router]
        Services[service layer: business rules BR-01..BR-10]
        Auth --> Services
        Events --> Services
        Regs --> Services
        Dash --> Services
    end
    Services --> DB[(PostgreSQL / SQLite)]
    DB --- Tables[users · events · registrations · attendance · audit_log · notifications]
```

## Design principles

- **Service layer owns business rules; routers stay thin.** Capacity, promotion, approval, and check-in logic live in `backend/app/services/`.
- **Database constraints back up application rules**: capacity/end-time check constraints, partial unique index for one active registration per event+email, unique attendance per registration.
- **Transactions around capacity**: registration locks the event row (`SELECT … FOR UPDATE` on PostgreSQL) and checks + inserts atomically, so the last seat cannot be sold twice.
- **Idempotent check-in**: repeat scans return `already_checked_in` with the original timestamp.
- **QR tokens are secrets**: only the SHA-256 hash is stored; the token is returned once at confirmation.
- **Notification outbox**: every attendee-facing message is a `notifications` row first, then delivered via SMTP if configured, else console-logged — no secrets needed to run the demo.
- **Tests mapped to acceptance criteria** (see traceability matrix).

## Schema (v1)

- `users` — id, name, email (unique), password_hash (PBKDF2), role (`organiser`/`volunteer`)
- `events` — id, title, description, topic, venue, starts_at, ends_at, capacity, approval_required, status, created_by
- `registrations` — id, event_id, attendee_name, attendee_email, status, waitlist_position, qr_token_hash, registered_at, cancelled_at
- `attendance` — id, registration_id (unique), checked_in_at, checked_in_by, method
- `audit_log` — id, entity_type, entity_id, action, actor, previous_status, new_status, metadata_json, created_at
- `notifications` — id, registration_id, type, status, subject, body, sent_at, error_message

## Later-phase options (only when justified)

Background reminder jobs, Redis cache for public pages, domain events for analytics, Power BI/Fabric export of KPI tables, Alembic-managed migrations for schema evolution beyond v1 `create_all`.
