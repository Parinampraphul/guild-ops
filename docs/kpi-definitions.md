# GuildOps — KPI Definitions

All KPIs are computed per event from `registrations`, `attendance`, and `audit_log` (`GET /api/events/{id}/kpis`).

| KPI | Formula | Source |
|---|---|---|
| Registered | confirmed + waitlisted + pending_approval | registrations |
| Confirmed | count of registrations with status `confirmed` | registrations |
| Waitlisted | count with status `waitlisted` | registrations |
| Attended | attendance rows for the event | attendance ⨝ registrations |
| No-shows | confirmed − attended | derived |
| RSVP-to-attendance conversion | attended / confirmed | derived |
| No-show rate | no-shows / confirmed | derived |
| Waitlist promotion rate | promotions / (currently waitlisted + promotions) | audit_log (`waitlist_promoted`) |
| Repeat attendee rate | attendees registered for ≥2 events / all attendees (roadmap: cross-event report) | registrations |
| Certificate claim rate | certificates claimed / certificate-eligible (roadmap) | notifications |

Notes for organisers: conversion is only meaningful after check-in closes; a high waitlist promotion rate with low conversion suggests over-registration or weak reminders; compare no-show rate by topic before increasing capacity.
