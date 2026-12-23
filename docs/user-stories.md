# GuildOps — User Stories & Acceptance Criteria

### US-01 — Create an event
As an organiser, I want to create and publish an event so attendees can register.

- Given valid event details and capacity greater than zero, when I publish, then the event appears on the public page.
- Given capacity of zero or a past start time, when I save/publish, then I see a validation error and nothing is published.

### US-02 — Register without overselling capacity
As an attendee, I want to register for an event so I can attend.

- Given seats are available, when I register, then my status is `confirmed` and I receive a QR pass.
- Given the event is full, when I register, then my status is `waitlisted` with a waitlist position.
- Given I already registered with the same email, when I register again, then I am told I am already registered.

### US-03 — Waitlist promotion
As a waitlisted attendee, I want to be promoted when a seat opens.

- Given a confirmed attendee cancels, when promotion runs, then the earliest waitlisted attendee becomes `confirmed`.
- The promoted attendee is notified and a QR pass is issued.
- The promotion is recorded in the audit log.

### US-04 — Door check-in
As a door volunteer, I want to scan a QR pass so attendance is recorded quickly.

- Given a valid confirmed pass, when I scan it, then attendance is recorded once.
- Given the same pass is scanned again, then I see "already checked in" with the original time.
- Given a waitlisted or cancelled pass, then check-in is rejected with a clear reason.

### US-05 — KPI dashboard
As an organiser, I want event KPIs so I can improve future events.

- Dashboard shows registered, confirmed, waitlisted, attended, no-show count, and conversion rate.
- Numbers match the underlying registration and attendance records.

### US-06 — Approval mode
As an organiser, I want to approve registrations for curated events.

- Given approval is required, registrations start as `pending_approval`.
- Approving when the event is full waitlists the attendee instead of overselling.
- Rejecting frees the email to register again later.

### US-07 — Certificate eligibility
As an organiser, I want the list of attendees eligible for certificates.

- Only attendees with recorded check-in appear on the list.
