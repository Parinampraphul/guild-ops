# GuildOps — Process Flow

## Event lifecycle

```mermaid
flowchart LR
    A[Draft] -->|publish, start in future| B[Published]
    B -->|organiser cancels| C[Cancelled]
    B -->|event day: check-in| D[Attendance recorded]
    D --> E[KPIs + certificate eligibility]
    A -->|organiser cancels| C
```

## Registration flow

```mermaid
flowchart TD
    R[Attendee registers] --> Dup{Active registration<br/>for this email?}
    Dup -->|yes| Reject409[409 Already registered]
    Dup -->|no| Approval{Approval<br/>required?}
    Approval -->|yes| Pending[pending_approval]
    Pending -->|organiser approves| Seat{Seat available?}
    Pending -->|organiser rejects| Rejected[rejected]
    Approval -->|no| Seat
    Seat -->|yes| Confirmed[confirmed + QR pass issued]
    Seat -->|no| Waitlisted[waitlisted with position]
    Confirmed -->|attendee cancels| Cancelled[cancelled, QR invalidated]
    Cancelled --> Promote[Earliest waitlisted promoted<br/>to confirmed + notified]
    Confirmed -->|door scan| CheckedIn[attendance recorded once]
    CheckedIn -->|repeat scan| Already[already_checked_in + original time]
```

Every transition writes an audit-log row (BR-08) and, where the attendee needs to know, a notification outbox row.
