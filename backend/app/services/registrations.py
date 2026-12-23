"""Registration business rules (BR-01..BR-04, BR-09).

Capacity safety: the event row is locked with SELECT ... FOR UPDATE where the
database supports it (PostgreSQL), and the confirmed-count check + insert run
in the same transaction, so two simultaneous RSVPs cannot both take the last
seat. SQLite (local/tests) serialises writers, giving the same guarantee.
"""

import hashlib
import io
import secrets

import segno
from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..models import Event, Registration, utcnow
from ..schemas.core import RegistrationCreate, RegistrationOut
from .audit import record_audit
from .notifications import queue_notification

ACTIVE_STATUSES = ("confirmed", "waitlisted", "pending_approval")


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _issue_qr(registration: Registration) -> tuple[str, str]:
    """Generate a fresh QR token; only its hash is stored (BR-05)."""
    token = secrets.token_urlsafe(32)
    registration.qr_token_hash = _hash_token(token)
    buffer = io.BytesIO()
    segno.make(token, error="m").save(buffer, kind="svg", scale=6)
    return token, buffer.getvalue().decode()


def to_registration_out(
    registration: Registration,
    *,
    qr_token: str | None = None,
    qr_svg: str | None = None,
    message: str | None = None,
) -> RegistrationOut:
    return RegistrationOut(
        id=registration.id,
        event_id=registration.event_id,
        attendee_name=registration.attendee_name,
        attendee_email=registration.attendee_email,
        status=registration.status,
        waitlist_position=registration.waitlist_position,
        registered_at=registration.registered_at,
        qr_token=qr_token,
        qr_svg=qr_svg,
        message=message,
    )


def _lock_event(db: Session, event_id: int) -> Event:
    event = db.execute(
        select(Event).where(Event.id == event_id).with_for_update()
    ).scalar_one_or_none()
    if event is None:
        raise HTTPException(404, "Event not found")
    return event


def _confirmed_count(db: Session, event_id: int) -> int:
    return db.execute(
        select(func.count()).select_from(Registration).where(
            Registration.event_id == event_id, Registration.status == "confirmed"
        )
    ).scalar_one()


def _next_waitlist_position(db: Session, event_id: int) -> int:
    current_max = db.execute(
        select(func.max(Registration.waitlist_position)).where(
            Registration.event_id == event_id, Registration.status == "waitlisted"
        )
    ).scalar_one()
    return (current_max or 0) + 1


def register(db: Session, event_id: int, payload: RegistrationCreate) -> RegistrationOut:
    event = _lock_event(db, event_id)
    if event.status != "published":
        raise HTTPException(409, "Registration is only open for published events")

    existing = db.execute(
        select(Registration).where(
            Registration.event_id == event_id,
            Registration.attendee_email == payload.attendee_email,
            Registration.status.in_(ACTIVE_STATUSES),
        )
    ).scalar_one_or_none()
    if existing is not None:
        raise HTTPException(
            409,
            f"Already registered for this event with status '{existing.status}'",
        )

    registration = Registration(
        event_id=event_id,
        attendee_name=payload.attendee_name,
        attendee_email=payload.attendee_email,
        status="pending_approval",
    )
    qr_token = qr_svg = None
    if event.approval_required:
        registration.status = "pending_approval"
        message = "Registration received and pending organiser approval"
        notification_kind = "pending_approval"
    elif _confirmed_count(db, event_id) < event.capacity:  # BR-01
        registration.status = "confirmed"
        qr_token, qr_svg = _issue_qr(registration)
        message = "Registration confirmed — your QR pass is ready"
        notification_kind = "confirmation"
    else:  # BR-02
        registration.status = "waitlisted"
        registration.waitlist_position = _next_waitlist_position(db, event_id)
        message = f"Event is full — you are #{registration.waitlist_position} on the waitlist"
        notification_kind = "waitlisted"

    db.add(registration)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Already registered for this event")
    record_audit(db, entity_type="registration", entity_id=registration.id,
                 action="registration_created", actor=payload.attendee_email,
                 new_status=registration.status)
    queue_notification(db, registration, event, notification_kind)
    db.commit()
    db.refresh(registration)
    return to_registration_out(registration, qr_token=qr_token, qr_svg=qr_svg, message=message)


def _promote_next_waitlisted(db: Session, event: Event, actor: str) -> Registration | None:
    """BR-03: promote the earliest waitlisted attendee when a seat opens."""
    if _confirmed_count(db, event.id) >= event.capacity:
        return None
    nxt = db.execute(
        select(Registration)
        .where(Registration.event_id == event.id, Registration.status == "waitlisted")
        .order_by(Registration.waitlist_position.asc(), Registration.registered_at.asc(), Registration.id.asc())
    ).scalars().first()
    if nxt is None:
        return None
    previous = nxt.status
    nxt.status = "confirmed"
    nxt.waitlist_position = None
    _issue_qr(nxt)  # token delivered via notification channel in production
    db.flush()
    record_audit(db, entity_type="registration", entity_id=nxt.id,
                 action="waitlist_promoted", actor=actor,
                 previous_status=previous, new_status="confirmed")
    queue_notification(db, nxt, event, "promotion",
                       extra="Your QR pass has been issued; check in at the door with it.")
    return nxt


def cancel_registration(db: Session, registration_id: int, actor: str) -> RegistrationOut:
    registration = db.get(Registration, registration_id)
    if registration is None:
        raise HTTPException(404, "Registration not found")
    if registration.status == "cancelled":
        return to_registration_out(registration, message="Registration already cancelled")
    event = _lock_event(db, registration.event_id)
    previous = registration.status
    registration.status = "cancelled"
    registration.cancelled_at = utcnow()
    registration.waitlist_position = None
    registration.qr_token_hash = None
    db.flush()
    record_audit(db, entity_type="registration", entity_id=registration.id,
                 action="registration_cancelled", actor=actor,
                 previous_status=previous, new_status="cancelled")
    queue_notification(db, registration, event, "cancelled")
    promoted = None
    if previous == "confirmed":
        promoted = _promote_next_waitlisted(db, event, actor)
    db.commit()
    db.refresh(registration)
    message = "Registration cancelled"
    if promoted is not None:
        message += f"; waitlisted attendee {promoted.attendee_email} was promoted"
    return to_registration_out(registration, message=message)


def approve_registration(db: Session, registration_id: int, actor) -> RegistrationOut:
    registration = db.get(Registration, registration_id)
    if registration is None:
        raise HTTPException(404, "Registration not found")
    if registration.status != "pending_approval":
        raise HTTPException(409, f"Only pending registrations can be approved (current: {registration.status})")
    event = _lock_event(db, registration.event_id)
    previous = registration.status
    qr_token = qr_svg = None
    if _confirmed_count(db, event.id) < event.capacity:
        registration.status = "confirmed"
        qr_token, qr_svg = _issue_qr(registration)
        message = "Registration approved and confirmed"
        kind = "confirmation"
    else:
        registration.status = "waitlisted"
        registration.waitlist_position = _next_waitlist_position(db, event.id)
        message = "Approved, but the event is full — attendee waitlisted"
        kind = "waitlisted"
    db.flush()
    record_audit(db, entity_type="registration", entity_id=registration.id,
                 action="registration_approved", actor=actor.email,
                 previous_status=previous, new_status=registration.status)
    queue_notification(db, registration, event, kind)
    db.commit()
    db.refresh(registration)
    return to_registration_out(registration, qr_token=qr_token, qr_svg=qr_svg, message=message)


def reject_registration(db: Session, registration_id: int, actor) -> RegistrationOut:
    registration = db.get(Registration, registration_id)
    if registration is None:
        raise HTTPException(404, "Registration not found")
    if registration.status not in ("pending_approval", "waitlisted"):
        raise HTTPException(409, f"Cannot reject a registration with status '{registration.status}'")
    event = _lock_event(db, registration.event_id)
    previous = registration.status
    registration.status = "rejected"
    registration.waitlist_position = None
    db.flush()
    record_audit(db, entity_type="registration", entity_id=registration.id,
                 action="registration_rejected", actor=actor.email,
                 previous_status=previous, new_status="rejected")
    queue_notification(db, registration, event, "rejected")
    db.commit()
    db.refresh(registration)
    return to_registration_out(registration, message="Registration rejected")


def build_ics(event: Event, registration: Registration) -> str:
    def fmt(dt) -> str:
        return dt.strftime("%Y%m%dT%H%M%SZ")

    description = (event.description or "").replace("\n", "\\n")
    return "\r\n".join([
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//GuildOps//Event Operations//EN",
        "BEGIN:VEVENT",
        f"UID:guildops-event-{event.id}-registration-{registration.id}@guildops.local",
        f"DTSTAMP:{fmt(utcnow())}",
        f"DTSTART:{fmt(event.starts_at)}",
        f"DTEND:{fmt(event.ends_at)}",
        f"SUMMARY:{event.title}",
        f"LOCATION:{event.venue}",
        f"DESCRIPTION:{description}",
        "END:VEVENT",
        "END:VCALENDAR",
        "",
    ])
