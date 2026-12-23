from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models import Attendance, AuditLog, Event, Registration
from ..schemas.core import KpiOut
from .events import event_counts


def event_kpis(db: Session, event: Event) -> KpiOut:
    counts = event_counts(db, event.id)
    confirmed = counts.get("confirmed", 0)
    waitlisted = counts.get("waitlisted", 0)
    attended = db.execute(
        select(func.count())
        .select_from(Attendance)
        .join(Registration, Attendance.registration_id == Registration.id)
        .where(Registration.event_id == event.id)
    ).scalar_one()
    registered = sum(
        counts.get(s, 0) for s in ("confirmed", "waitlisted", "pending_approval")
    )
    promotions = db.execute(
        select(func.count()).select_from(AuditLog).where(
            AuditLog.entity_type == "registration",
            AuditLog.action == "waitlist_promoted",
            AuditLog.entity_id.in_(
                select(Registration.id).where(Registration.event_id == event.id)
            ),
        )
    ).scalar_one()
    ever_waitlisted = waitlisted + promotions
    no_shows = max(confirmed - attended, 0)
    return KpiOut(
        event_id=event.id,
        capacity=event.capacity,
        registered=registered,
        confirmed=confirmed,
        waitlisted=waitlisted,
        pending_approval=counts.get("pending_approval", 0),
        cancelled=counts.get("cancelled", 0),
        attended=attended,
        no_shows=no_shows,
        conversion_rate=round(attended / confirmed, 4) if confirmed else 0.0,
        no_show_rate=round(no_shows / confirmed, 4) if confirmed else 0.0,
        waitlist_promotion_rate=round(promotions / ever_waitlisted, 4) if ever_waitlisted else 0.0,
    )
