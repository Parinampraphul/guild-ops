from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Event, User
from ..schemas.core import EventCreate, EventOut, EventUpdate
from ..security import get_optional_user, require_organiser
from ..services import events as event_service

router = APIRouter(prefix="/api/events", tags=["events"])


@router.get("", response_model=list[EventOut])
def list_events(
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_user),
    include_unpublished: bool = Query(default=False),
):
    query = select(Event).order_by(Event.starts_at.asc())
    # Public sees published events; organisers may ask for everything.
    if not (include_unpublished and user is not None and user.role == "organiser"):
        query = query.where(Event.status == "published")
    return [event_service.to_event_out(db, e) for e in db.execute(query).scalars().all()]


@router.post("", response_model=EventOut, status_code=201)
def create_event(payload: EventCreate, db: Session = Depends(get_db),
                 user: User = Depends(require_organiser)):
    event = event_service.create_event(db, payload, user)
    return event_service.to_event_out(db, event)


@router.get("/{event_id}", response_model=EventOut)
def get_event(event_id: int, db: Session = Depends(get_db)):
    return event_service.to_event_out(db, event_service.get_event_or_404(db, event_id))


@router.patch("/{event_id}", response_model=EventOut)
def update_event(event_id: int, payload: EventUpdate, db: Session = Depends(get_db),
                 user: User = Depends(require_organiser)):
    event = event_service.get_event_or_404(db, event_id)
    return event_service.to_event_out(db, event_service.update_event(db, event, payload, user))


@router.post("/{event_id}/publish", response_model=EventOut)
def publish_event(event_id: int, db: Session = Depends(get_db),
                  user: User = Depends(require_organiser)):
    event = event_service.get_event_or_404(db, event_id)
    return event_service.to_event_out(db, event_service.publish_event(db, event, user))


@router.post("/{event_id}/cancel", response_model=EventOut)
def cancel_event(event_id: int, db: Session = Depends(get_db),
                 user: User = Depends(require_organiser)):
    event = event_service.get_event_or_404(db, event_id)
    return event_service.to_event_out(db, event_service.cancel_event(db, event, user))
