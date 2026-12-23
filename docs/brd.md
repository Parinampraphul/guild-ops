# GuildOps — Business Requirements Document (BRD)

## Business need

Community organisers (e.g. The Data & AI Guild) run events with spreadsheets and forms. Oversold venues, unfair waitlists, lost attendance records, and no conversion metrics are the recurring pain points. GuildOps provides one system of record for the event lifecycle: creation → registration → check-in → reporting → certificate eligibility.

## Stakeholders

- Community Manager / organiser (primary)
- Door volunteers
- Attendees
- Community leadership reviewing event KPIs

## Core business rules

| ID | Rule |
|---|---|
| BR-01 | An event has a fixed capacity. Confirmed registrations must never exceed capacity. |
| BR-02 | When capacity is full, new registrations join the waitlist in registration order, with a visible position. |
| BR-03 | When a confirmed attendee cancels, the earliest waitlisted attendee is promoted automatically and notified. |
| BR-04 | A cancelled registration cannot check in. |
| BR-05 | A QR pass can be used for check-in only once; a repeat scan reports "already checked in" with the original time. |
| BR-06 | Check-in is allowed only for confirmed attendees of a published event. Waitlisted, pending, and rejected registrations are rejected with a clear reason. |
| BR-07 | Certificate eligibility requires recorded attendance. |
| BR-08 | Every status change is written to the audit log with actor, timestamp, and previous/new status. |
| BR-09 | Duplicate active registration for the same event and email is prevented (re-registration after cancelling is allowed). |
| BR-10 | Organiser-only actions require organiser authentication; door check-in requires organiser or volunteer authentication. |

## Success measures

See [kpi-definitions.md](kpi-definitions.md): RSVP-to-attendance conversion, no-show rate, waitlist promotion rate, repeat attendee rate.
