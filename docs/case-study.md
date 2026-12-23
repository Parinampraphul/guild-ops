# GuildOps — Portfolio Case Study

## Who I am
I'm Praphul Parinam, a Trainee Software Engineer at Sparity and Community Manager for The Data & AI Guild. My background is business analysis — stakeholder discovery, requirements, user stories, acceptance criteria, Agile delivery. GuildOps is how I turned that into a working product: I acted as product owner and reviewer, and built the application with AI assistance.

## The problem I knew first-hand
Running community events meant spreadsheets for RSVPs, manual waitlist juggling, and no reliable answer to "who actually showed up?" — which also made certificate eligibility guesswork. I wrote the product brief, BRD/FRD, process flow, user stories, and KPI definitions before writing code (see `docs/`).

## What I built
A modular-monolith FastAPI + PostgreSQL application (SQLite fallback locally) with a single-page frontend:

- Capacity-safe registration: the event row is locked in a transaction so the last seat can't be sold twice.
- Fair waitlists with automatic promotion when a confirmed attendee cancels.
- Optional approval mode for curated events.
- QR passes (hashed tokens, single-use, idempotent door check-in) plus manual check-in.
- KPI dashboard: conversion, no-show rate, waitlist promotion rate.
- Certificate-eligible list driven by recorded attendance.
- Audit log for every status change; notification outbox + .ics calendar invites.
- 30+ automated tests mapped to acceptance criteria in a traceability matrix; CI on every push.

## Decisions I'm proud of
- **Product before code.** Business rules BR-01…BR-10 have IDs, and every rule traces to a story, an API, and a test.
- **Database-enforced rules.** Partial unique index for duplicate prevention, unique attendance row for QR single-use — not just application checks.
- **Deliberate exclusions.** No payments, multi-tenancy, Kafka, or microservices in v1. The ADRs record why, and what would change my mind.

## What I'd do next
Deploy a public demo, add Alembic migrations, reminder emails via a background job, repeat-attendee reporting across events, and a Power BI/Fabric export of the KPI tables for community leadership.

## Reflection
Business analysis taught me to ask "what rule must never break?" Development taught me to make the database enforce the answer. GuildOps is where those two halves of my career meet.
