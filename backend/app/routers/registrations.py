from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Registration, User
from ..schemas.core import RegistrationCreate, RegistrationOut
from ..security import get_optional_user, require_organiser
from ..services import registrations as reg_service
from ..services.events import get_event_or_404

router = APIRouter(tags=["registrations"])


@router.post("/api/events/{event_id}/registrations", response_model=RegistrationOut, status_code=201)
def register(event_id: int, payload: RegistrationCreate, db: Session = Depends(get_db)):
    return reg_service.register(db, event_id, payload)


@router.get("/api/events/{event_id}/registrations", response_model=list[RegistrationOut])
def list_registrations(event_id: int, db: Session = Depends(get_db),
                       user: User = Depends(require_organiser)):
    get_event_or_404(db, event_id)
    rows = db.execute(
        select(Registration)
        .where(Registration.event_id == event_id)
        .order_by(Registration.registered_at.asc(), Registration.id.asc())
    ).scalars().all()
    return [reg_service.to_registration_out(r) for r in rows]


@router.delete("/api/registrations/{registration_id}", response_model=RegistrationOut)
def cancel_registration(
    registration_id: int,
    email: str | None = Query(default=None),
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_user),
):
    registration = db.get(Registration, registration_id)
    if registration is None:
        raise HTTPException(404, "Registration not found")
    is_organiser = user is not None and user.role == "organiser"
    is_owner = email is not None and email.strip().lower() == registration.attendee_email
    if not (is_organiser or is_owner):
        raise HTTPException(403, "Provide the registration email or log in as organiser to cancel")
    actor = user.email if is_organiser else registration.attendee_email
    return reg_service.cancel_registration(db, registration_id, actor)


@router.post("/api/registrations/{registration_id}/approve", response_model=RegistrationOut)
def approve(registration_id: int, db: Session = Depends(get_db),
            user: User = Depends(require_organiser)):
    return reg_service.approve_registration(db, registration_id, user)


@router.post("/api/registrations/{registration_id}/reject", response_model=RegistrationOut)
def reject(registration_id: int, db: Session = Depends(get_db),
           user: User = Depends(require_organiser)):
    return reg_service.reject_registration(db, registration_id, user)


@router.get("/api/registrations/{registration_id}/calendar.ics")
def calendar_invite(
    registration_id: int,
    email: str | None = Query(default=None),
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_user),
):
    registration = db.get(Registration, registration_id)
    if registration is None:
        raise HTTPException(404, "Registration not found")
    is_organiser = user is not None and user.role == "organiser"
    is_owner = email is not None and email.strip().lower() == registration.attendee_email
    if not (is_organiser or is_owner):
        raise HTTPException(403, "Provide the registration email or log in as organiser")
    ics = reg_service.build_ics(registration.event, registration)
    return Response(
        content=ics,
        media_type="text/calendar",
        headers={"Content-Disposition": f'attachment; filename="guildops-event-{registration.event_id}.ics"'},
    )
