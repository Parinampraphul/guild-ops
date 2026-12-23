import csv
import io

from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import AuditLog, Registration, User
from ..schemas.core import (
    AttendanceOut,
    AuditLogOut,
    CertificateEligibleOut,
    CheckInOut,
    CheckInRequest,
    KpiOut,
)
from ..security import require_organiser, require_staff
from ..services import checkin as checkin_service
from ..services.events import get_event_or_404
from ..services.kpis import event_kpis

router = APIRouter(tags=["dashboard"])


@router.post("/api/check-in", response_model=CheckInOut)
def check_in(payload: CheckInRequest, db: Session = Depends(get_db),
             user: User = Depends(require_staff)):
    return checkin_service.check_in(db, payload, user)


def _attendance_rows(db: Session, event_id: int) -> list[AttendanceOut]:
    registrations = db.execute(
        select(Registration)
        .where(Registration.event_id == event_id)
        .order_by(Registration.attendee_name.asc())
    ).scalars().all()
    rows = []
    for reg in registrations:
        att = reg.attendance
        rows.append(AttendanceOut(
            registration_id=reg.id,
            attendee_name=reg.attendee_name,
            attendee_email=reg.attendee_email,
            registration_status=reg.status,
            checked_in=att is not None,
            checked_in_at=att.checked_in_at if att else None,
            method=att.method if att else None,
        ))
    return rows


@router.get("/api/events/{event_id}/attendance", response_model=list[AttendanceOut])
def attendance(event_id: int, db: Session = Depends(get_db),
               user: User = Depends(require_staff)):
    get_event_or_404(db, event_id)
    return _attendance_rows(db, event_id)


@router.get("/api/events/{event_id}/kpis", response_model=KpiOut)
def kpis(event_id: int, db: Session = Depends(get_db),
         user: User = Depends(require_organiser)):
    return event_kpis(db, get_event_or_404(db, event_id))


@router.get("/api/events/{event_id}/certificate-eligible",
            response_model=list[CertificateEligibleOut])
def certificate_eligible(event_id: int, db: Session = Depends(get_db),
                         user: User = Depends(require_organiser)):
    """BR-07: eligibility requires recorded attendance."""
    get_event_or_404(db, event_id)
    rows = db.execute(
        select(Registration)
        .where(Registration.event_id == event_id, Registration.status == "confirmed")
        .order_by(Registration.attendee_name.asc())
    ).scalars().all()
    return [
        CertificateEligibleOut(
            registration_id=r.id,
            attendee_name=r.attendee_name,
            attendee_email=r.attendee_email,
            checked_in_at=r.attendance.checked_in_at,
        )
        for r in rows if r.attendance is not None
    ]


@router.get("/api/events/{event_id}/export.csv")
def export_csv(event_id: int, db: Session = Depends(get_db),
               user: User = Depends(require_organiser)):
    get_event_or_404(db, event_id)
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["registration_id", "attendee_name", "attendee_email",
                     "registration_status", "checked_in", "checked_in_at", "method"])
    for row in _attendance_rows(db, event_id):
        writer.writerow([
            row.registration_id, row.attendee_name, row.attendee_email,
            row.registration_status, str(row.checked_in).lower(),
            row.checked_in_at.isoformat() if row.checked_in_at else "",
            row.method or "",
        ])
    return Response(
        content=buffer.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="guildops-event-{event_id}-attendance.csv"'},
    )


@router.get("/api/audit-log", response_model=list[AuditLogOut])
def audit_log(db: Session = Depends(get_db), user: User = Depends(require_organiser),
              limit: int = 200):
    rows = db.execute(
        select(AuditLog).order_by(AuditLog.created_at.desc(), AuditLog.id.desc()).limit(limit)
    ).scalars().all()
    return [
        AuditLogOut(id=r.id, entity_type=r.entity_type, entity_id=r.entity_id,
                    action=r.action, actor=r.actor, previous_status=r.previous_status,
                    new_status=r.new_status, created_at=r.created_at)
        for r in rows
    ]
