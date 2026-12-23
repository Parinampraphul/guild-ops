from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models import Event, Registration, utcnow
from ..schemas.core import EventCreate, EventOut, EventUpdate
from .audit import record_audit


def event_counts(db: Session, event_id: int) -> dict[str, int]:
    rows = db.execute(
        select(Registration.status, func.count())
        .where(Registration.event_id == event_id)
        .group_by(Registration.status)
    ).all()
    return {status: count for status, count in rows}


def to_event_out(db: Session, event: Event) -> EventOut:
    counts = event_counts(db, event.id)
    confirmed = counts.get("confirmed", 0)
    return EventOut(
        id=event.id,
        title=event.title,
        description=event.description,
        topic=event.topic,
        venue=event.venue,
        starts_at=event.starts_at,
        ends_at=event.ends_at,
        capacity=event.capacity,
        approval_required=event.approval_required,
        status=event.status,
        confirmed_count=confirmed,
        waitlisted_count=counts.get("waitlisted", 0),
        seats_left=max(event.capacity - confirmed, 0),
    )


def _validate_times(starts_at, ends_at) -> None:
    if ends_at <= starts_at:
        raise HTTPException(422, "Event end time must be after the start time")


def create_event(db: Session, payload: EventCreate, actor) -> Event:
    _validate_times(payload.starts_at, payload.ends_at)
    event = Event(**payload.model_dump(), status="draft", created_by=actor.id)
    db.add(event)
    db.flush()
    record_audit(db, entity_type="event", entity_id=event.id, action="event_created",
                 actor=actor.email, new_status="draft")
    db.commit()
    db.refresh(event)
    return event


def get_event_or_404(db: Session, event_id: int) -> Event:
    event = db.get(Event, event_id)
    if event is None:
        raise HTTPException(404, "Event not found")
    return event


def update_event(db: Session, event: Event, payload: EventUpdate, actor) -> Event:
    data = payload.model_dump(exclude_unset=True)
    starts_at = data.get("starts_at", event.starts_at)
    ends_at = data.get("ends_at", event.ends_at)
    _validate_times(starts_at, ends_at)
    if "capacity" in data and data["capacity"] is not None:
        confirmed = event_counts(db, event.id).get("confirmed", 0)
        if data["capacity"] < confirmed:
            raise HTTPException(
                422,
                f"Capacity cannot be reduced below the {confirmed} already-confirmed registrations",
            )
    for field, value in data.items():
        setattr(event, field, value)
    record_audit(db, entity_type="event", entity_id=event.id, action="event_updated",
                 actor=actor.email, previous_status=event.status, new_status=event.status)
    db.commit()
    db.refresh(event)
    return event


def publish_event(db: Session, event: Event, actor) -> Event:
    if event.status == "cancelled":
        raise HTTPException(409, "A cancelled event cannot be published")
    if event.capacity <= 0:
        raise HTTPException(422, "Capacity must be greater than zero")
    if event.starts_at <= utcnow():
        raise HTTPException(422, "Cannot publish an event that starts in the past")
    previous = event.status
    event.status = "published"
    record_audit(db, entity_type="event", entity_id=event.id, action="event_published",
                 actor=actor.email, previous_status=previous, new_status="published")
    db.commit()
    db.refresh(event)
    return event


def cancel_event(db: Session, event: Event, actor) -> Event:
    previous = event.status
    event.status = "cancelled"
    record_audit(db, entity_type="event", entity_id=event.id, action="event_cancelled",
                 actor=actor.email, previous_status=previous, new_status="cancelled")
    db.commit()
    db.refresh(event)
    return event
