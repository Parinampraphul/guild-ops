# ADR-003: QR check-in with hashed, single-use tokens

**Status:** Accepted

## Context
Door check-in must be fast and forgery-resistant enough for community events, and a pass must work only once (BR-05) while repeat scans should inform, not error.

## Decision
- At confirmation, generate a random 32-byte URL-safe token; store only its SHA-256 hash; return the token + SVG QR code once.
- Check-in looks up the hash, verifies status rules (BR-04, BR-06), and inserts the unique attendance row.
- Repeat scans return `already_checked_in` with the original timestamp (idempotent).
- Cancellation clears the token hash, invalidating the pass.
- Manual check-in by registration id is supported for door volunteers when a pass is unavailable.

## Consequences
A database leak does not expose usable passes. Attendees who lose their pass need organiser help (manual check-in), which matches real door operations.
