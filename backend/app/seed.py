"""Seed demo data so reviewers can run GuildOps immediately.

Usage (from backend/):  python -m app.seed

Demo credentials are for LOCAL use only and are configurable via
DEMO_ORGANISER_EMAIL / DEMO_ORGANISER_PASSWORD (see .env.example).
Defaults: organiser@guildops.local / demo1234 (volunteer likewise).
"""

from datetime import timedelta

from sqlalchemy import select

from .config import settings
from .database import SessionLocal, init_db
from .models import Attendance, Event, Registration, User, utcnow
from .schemas.core import RegistrationCreate
from .security import hash_password
from .services import registrations as reg_service
from .services.audit import record_audit


def _ensure_user(db, name: str, email: str, password: str, role: str) -> User:
    user = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
    if user is None:
        user = User(name=name, email=email, password_hash=hash_password(password), role=role)
        db.add(user)
        db.flush()
    return user


def seed() -> None:
    init_db()
    db = SessionLocal()
    try:
        organiser = _ensure_user(db, "Demo Organiser", settings.demo_organiser_email,
                                 settings.demo_organiser_password, "organiser")
        volunteer = _ensure_user(db, "Demo Volunteer", settings.demo_volunteer_email,
                                 settings.demo_volunteer_password, "volunteer")
        db.commit()

        if db.execute(select(Event)).scalars().first() is not None:
            print("Seed data already present — skipping.")
            return

        now = utcnow()
        upcoming = Event(
            title="Apache Kafka in Practice — Hyderabad Meetup",
            description="Hands-on Kafka producers, consumers and schema registry, "
                        "with community lightning talks.",
            topic="Apache Kafka",
            venue="Sparity, Hyderabad",
            starts_at=now + timedelta(days=7),
            ends_at=now + timedelta(days=7, hours=3),
            capacity=3,
            approval_required=False,
            status="published",
            created_by=organiser.id,
        )
        approval_event = Event(
            title="Data & AI Guild — Portfolio Review Night",
            description="Bring your project; get structured feedback from guild members. "
                        "Approval required to keep the room balanced.",
            topic="Career / Portfolio",
            venue="Hyderabad",
            starts_at=now + timedelta(days=14),
            ends_at=now + timedelta(days=14, hours=2),
            capacity=20,
            approval_required=True,
            status="published",
            created_by=organiser.id,
        )
        past = Event(
            title="Microsoft Fabric Deep Dive",
            description="Lakehouse, pipelines and Power BI integration walkthrough.",
            topic="Microsoft Fabric",
            venue="Hyderabad",
            starts_at=now - timedelta(days=7),
            ends_at=now - timedelta(days=7) + timedelta(hours=2),
            capacity=10,
            approval_required=False,
            status="completed",
            created_by=organiser.id,
        )
        db.add_all([upcoming, approval_event, past])
        db.commit()

        # Capacity 3 with 5 RSVPs -> 3 confirmed, 2 waitlisted (BR-01/BR-02 demo).
        for i in range(1, 6):
            reg_service.register(db, upcoming.id, RegistrationCreate(
                attendee_name=f"Demo Attendee {i}",
                attendee_email=f"attendee{i}@example.com",
            ))
        reg_service.register(db, approval_event.id, RegistrationCreate(
            attendee_name="Pending Person", attendee_email="pending@example.com",
        ))

        # Past event with attendance, so KPIs / certificate list have data.
        for i in range(1, 5):
            reg = Registration(
                event_id=past.id,
                attendee_name=f"Fabric Fan {i}",
                attendee_email=f"fabric{i}@example.com",
                status="confirmed",
                registered_at=now - timedelta(days=10),
            )
            db.add(reg)
            db.flush()
            if i <= 3:  # 3 attended, 1 no-show
                db.add(Attendance(registration_id=reg.id, checked_in_by=volunteer.id,
                                  method="qr", checked_in_at=past.starts_at + timedelta(minutes=10)))
                record_audit(db, entity_type="registration", entity_id=reg.id,
                             action="checked_in", actor=volunteer.email,
                             previous_status="confirmed", new_status="attended")
        db.commit()
        print("Seeded GuildOps demo data.")
        print(f"  Organiser: {settings.demo_organiser_email} / {settings.demo_organiser_password}")
        print(f"  Volunteer: {settings.demo_volunteer_email} / {settings.demo_volunteer_password}")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
