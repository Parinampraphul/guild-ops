# GuildOps — Product Brief

**One line:** GuildOps is an event-operations platform for tech communities that replaces spreadsheet RSVP tracking with capacity-safe registration, waitlist promotion, QR check-in, and KPI reporting.

## Problem

Tech-community events are usually run from spreadsheets, forms, chat threads, and manual follow-ups. Organisers struggle to answer simple questions:

- Who registered, who was approved, and who actually attended?
- Is the venue over capacity? Who is on the waitlist, and in what order?
- Which topics bring repeat attendees, and which events have high no-show rates?
- Who is eligible for a certificate after the event?
- Were calendar invites and confirmations sent?

## Target users

| User | Goal |
|---|---|
| Organiser / Community Manager | Create events, manage capacity, approve attendees, see KPIs |
| Attendee | Register, receive confirmation + calendar invite, check in with a QR pass |
| Door Volunteer | Check attendees in quickly by QR token or manual search |

## Product goals

1. Replace spreadsheet-based RSVP and attendance tracking.
2. Prevent over-capacity registrations and manage waitlists fairly (first-come order).
3. Measure RSVP-to-attendance conversion and no-show rate.
4. Connect attendance to certificate eligibility.
5. Demonstrate end-to-end delivery: discovery → requirements → backlog → build → test → measure.

## In scope (v1)

Organiser/volunteer login, event CRUD + publish/cancel, public event listing with seats left, RSVP with transactional capacity enforcement, waitlist with automatic promotion, optional approval mode, QR passes, idempotent door check-in, attendance list + CSV export, KPI dashboard, certificate-eligible list, confirmation notifications + .ics calendar invites, audit log.

## Out of scope (v1)

Payments/ticketing revenue, multi-tenant communities, native mobile apps, Kafka/Redis/microservices, AI recommendations, public social features. These are deliberately excluded: the value is a clean, explainable system, not maximum technology count.
