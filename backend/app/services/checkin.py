"""Door check-in (BR-04, BR-05, BR-06). Idempotent: a second scan returns
'already_checked_in' with the original timestamp instead of erroring."""

import hashlib

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Attendance, Registration
from ..schemas.core import CheckInOut, CheckInRequest
from .audit import record_audit


def check_in(db: Session, payload: CheckInRequest, actor) -> CheckInOut:
    if payload.qr_token:
        token_hash = hashlib.sha256(payload.qr_token.encode()).hexdigest()
        registration = db.execute(
            select(Registration).where(Registration.qr_token_hash == token_hash)
        ).scalar_one_or_none()
        method = "qr"
        if registration is None:
            raise HTTPException(404, "QR pass not recognised")
    elif payload.registration_id is not None:
        registration = db.get(Registration, payload.registration_id)
        method = "manual"
        if registration is None:
            raise HTTPException(404, "Registration not found")
    else:
        raise HTTPException(422, "Provide either qr_token or registration_id")

    event = registration.event
    if registration.status == "cancelled":
        raise HTTPException(409, "This registration was cancelled and cannot check in")
    if registration.status == "waitlisted":
        raise HTTPException(409, "Waitlisted attendees cannot check in until promoted")
    if registration.status == "pending_approval":
        raise HTTPException(409, "Registration is still pending organiser approval")
    if registration.status == "rejected":
        raise HTTPException(409, "This registration was rejected")
    if event.status != "published":
        raise HTTPException(409, f"Check-in is only open for published events (event is {event.status})")

    existing = db.execute(
        select(Attendance).where(Attendance.registration_id == registration.id)
    ).scalar_one_or_none()
    if existing is not None:
        return CheckInOut(
            registration_id=registration.id,
            attendee_name=registration.attendee_name,
            attendee_email=registration.attendee_email,
            event_id=event.id,
            status="already_checked_in",
            checked_in_at=existing.checked_in_at,
            method=existing.method,
        )

    attendance = Attendance(registration_id=registration.id, checked_in_by=actor.id, method=method)
    db.add(attendance)
    db.flush()
    record_audit(db, entity_type="registration", entity_id=registration.id,
                 action="checked_in", actor=actor.email,
                 previous_status=registration.status, new_status="attended",
                 metadata={"method": method})
    db.commit()
    db.refresh(attendance)
    return CheckInOut(
        registration_id=registration.id,
        attendee_name=registration.attendee_name,
        attendee_email=registration.attendee_email,
        event_id=event.id,
        status="checked_in",
        checked_in_at=attendance.checked_in_at,
        method=method,
    )
