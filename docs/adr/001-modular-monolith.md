# ADR-001: Modular monolith for v1

**Status:** Accepted

## Context
GuildOps v1 serves one community's event operations. The portfolio goal is a clean, explainable system that demonstrates requirements-to-code delivery, not maximum technology count.

## Decision
Build a modular monolith: one FastAPI application with a service layer (`events`, `registrations`, `checkin`, `kpis`, `notifications`), one PostgreSQL database, and a single-page frontend served by the API. No Kafka, Redis, or microservices in v1.

## Alternatives considered
- **Microservices** — operational overhead with no scaling need at community-event volume; makes transactional capacity rules harder.
- **Kafka/Redis from day one** — interesting, but no business problem in v1 requires streaming or caching.

## Consequences
Simple to run (`docker compose up`), test, and explain. Module boundaries keep a future split possible.

## Revisit when
Multiple communities (multi-tenancy), reminder volume needing background jobs, or public-page traffic needing a cache.
