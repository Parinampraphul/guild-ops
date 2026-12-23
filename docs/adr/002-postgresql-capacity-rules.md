# ADR-002: PostgreSQL transactions + constraints for capacity rules

**Status:** Accepted

## Context
BR-01 (never oversell) and BR-09 (no duplicate active registration) must hold even when two attendees register for the last seat at the same moment. Application-level checks alone race.

## Decision
- Registration runs in one transaction that locks the event row (`SELECT … FOR UPDATE` on PostgreSQL), counts confirmed registrations, then inserts.
- A partial unique index enforces one active registration per (event, email), excluding cancelled/rejected rows so re-registration works.
- Check constraints enforce `capacity > 0` and `ends_at > starts_at`; a unique constraint enforces one attendance row per registration (BR-05).
- SQLite is the local/test fallback (writers serialise); PostgreSQL is the production database via `DATABASE_URL`.

## Consequences
The database is the final arbiter of the business rules, not just the code. Schema is created with SQLAlchemy `create_all` in v1; Alembic migrations are the documented next step before schema changes in production.
