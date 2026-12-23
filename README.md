# GuildOps — Event Operations for Tech Communities

**Capacity-safe RSVP, fair waitlists with automatic promotion, QR door check-in, and KPI reporting — built from a business analyst's requirements to a working, tested FastAPI + PostgreSQL application.**

GuildOps replaces the spreadsheets, forms, and chat threads community organisers use to run events. It manages the full lifecycle: event creation → registration → approval/waitlist → QR check-in → attendance reporting → certificate eligibility. Start with the [product brief](docs/product-brief.md).

## Who it's for

| User | Goal |
|---|---|
| Organiser / Community Manager | Create events, manage capacity, approve attendees, see KPIs |
| Attendee | Register, get confirmation + calendar invite, check in with a QR pass |
| Door Volunteer | Check attendees in quickly by QR token or manual search |

## Key features

- **Organiser & volunteer login** — PBKDF2-hashed passwords, signed expiring tokens, role-based access
- **Events** — create/edit/publish/cancel with validation (capacity > 0, end after start, no publishing past events); public listing shows seats left
- **Capacity-safe RSVP** — registration locks the event row in a transaction, so confirmed registrations can never exceed capacity
- **Waitlist + automatic promotion** — first-come order with visible positions; cancelling a confirmed seat promotes the earliest waitlisted attendee and notifies them
- **Approval mode** — optional per event; approving into a full event waitlists instead of overselling
- **QR passes** — random token returned once, stored only as a SHA-256 hash, rendered as SVG
- **Idempotent door check-in** — QR token or manual registration id; repeat scans report "already checked in" with the original time; cancelled/waitlisted/pending passes are rejected with a clear reason
- **KPI dashboard** — registered, confirmed, waitlisted, attended, no-shows, RSVP-to-attendance conversion, no-show rate, waitlist promotion rate
- **Certificate-eligible list** — driven by recorded attendance, plus attendance CSV export
- **Notifications + calendar invites** — confirmation/promotion outbox (SMTP when configured, console otherwise) and downloadable `.ics` invites
- **Audit log** — every status change with actor and previous/new status

## Core business rules

BR-01 capacity never exceeded · BR-02 waitlist in registration order · BR-03 automatic promotion on cancel · BR-04 cancelled cannot check in · BR-05 QR single-use · BR-06 confirmed-only check-in · BR-07 certificate eligibility requires attendance · BR-08 audit every status change · BR-09 no duplicate active registration per event+email · BR-10 organiser actions require organiser auth. Full text in the [BRD](docs/brd.md); every rule traces to a story, API, and test in the [traceability matrix](docs/traceability-matrix.md).

## Architecture

Modular monolith — one FastAPI app, PostgreSQL in production (SQLite fallback locally), single-page frontend with no build step. Service layer owns the business rules; routers stay thin; database constraints back up application checks. Diagram and rationale: [docs/architecture.md](docs/architecture.md) and [ADRs](docs/adr/).

```text
guildops/
  backend/app/     FastAPI app: routers → services (business rules) → models
  backend/tests/   pytest suite mapped to acceptance criteria
  frontend/        single-page HTML/CSS/JS served by the API
  docs/            product brief, BRD, FRD, stories, KPIs, ADRs, traceability
  docker-compose.yml
```

## Run it

### Docker (app + PostgreSQL, seeded demo data)

```bash
docker compose up --build
# open http://localhost:8000
```

### Local (SQLite, no Docker)

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m app.seed
uvicorn app.main:app --reload
# open http://localhost:8000  ·  API docs at /docs  ·  health at /health
```

**Demo logins (local only, configurable via env — see `.env.example`):**
organiser `organiser@guildops.local` / `demo1234` · volunteer `volunteer@guildops.local` / `demo1234`.
The seed creates a capacity-3 meetup with 5 RSVPs (waitlist demo), an approval-required event, and a past event with attendance so KPIs and the certificate list have data.

## API overview

```text
POST   /api/auth/login
GET    /api/events                      (public; ?include_unpublished=true for organisers)
POST   /api/events                      PATCH /api/events/{id}
POST   /api/events/{id}/publish         POST  /api/events/{id}/cancel
POST   /api/events/{id}/registrations   GET   /api/events/{id}/registrations (organiser)
DELETE /api/registrations/{id}?email=…  (owner or organiser)
POST   /api/registrations/{id}/approve  POST  /api/registrations/{id}/reject
GET    /api/registrations/{id}/calendar.ics
POST   /api/check-in                    (staff; qr_token or registration_id)
GET    /api/events/{id}/attendance      GET   /api/events/{id}/kpis
GET    /api/events/{id}/certificate-eligible
GET    /api/events/{id}/export.csv      GET   /api/audit-log (organiser)
```

## KPI definitions

Conversion = attended / confirmed · No-show rate = (confirmed − attended) / confirmed · Waitlist promotion rate = promotions / (waitlisted + promotions). Full definitions and source tables: [docs/kpi-definitions.md](docs/kpi-definitions.md).

## Testing

```bash
cd backend
pip install -r requirements-dev.txt
python -m pytest tests -q
```

The suite covers auth and event validation, capacity never exceeded with waitlist positions, duplicate prevention and re-registration after cancel, promotion order + audit trail, approval flow, QR/manual check-in idempotency and rejections, KPI accuracy on a seeded scenario, certificate eligibility, CSV export, and .ics generation. CI (GitHub Actions) runs it on every push and PR.

## Product documents

[Product brief](docs/product-brief.md) · [BRD](docs/brd.md) · [FRD](docs/frd.md) · [Process flow](docs/process-flow.md) · [User stories & acceptance criteria](docs/user-stories.md) · [KPI definitions](docs/kpi-definitions.md) · [Architecture](docs/architecture.md) · [Traceability matrix](docs/traceability-matrix.md) · [ADRs](docs/adr/) · [Case study](docs/case-study.md)

## Roadmap

Deploy a public demo · Alembic migrations · reminder emails via background jobs · repeat-attendee reporting across events · Power BI/Fabric KPI export · multi-community tenancy (only when a second community needs it).

## What I learned — BA to builder

I'm Praphul Parinam, a business analyst becoming a software developer. GuildOps is my proof of the full journey: stakeholder problem → requirements with rule IDs → user stories and acceptance criteria → a working, tested application built with AI assistance, with me as product owner and reviewer. Business analysis taught me to ask "what rule must never break?"; development taught me to make the database enforce the answer. Longer reflection: [docs/case-study.md](docs/case-study.md).

## License

MIT — see [LICENSE](LICENSE).
