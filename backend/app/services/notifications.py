"""Notification outbox.

Every confirmation/promotion writes a row to `notifications`. If SMTP env
vars are configured the message is sent; otherwise it is logged to the
console and marked sent via the console backend, so local/demo runs need
no secrets. See .env.example for SMTP settings.
"""

import logging
import smtplib
from email.message import EmailMessage

from sqlalchemy.orm import Session

from ..config import settings
from ..models import Event, Notification, Registration, utcnow

logger = logging.getLogger("guildops.notifications")


def queue_notification(
    db: Session, registration: Registration, event: Event, kind: str, extra: str = ""
) -> Notification:
    subjects = {
        "confirmation": f"You're confirmed for {event.title}",
        "promotion": f"A seat opened up — you're confirmed for {event.title}",
        "waitlisted": f"You're on the waitlist for {event.title}",
        "pending_approval": f"Registration received for {event.title}",
        "rejected": f"Update on your registration for {event.title}",
        "cancelled": f"Registration cancelled for {event.title}",
    }
    body = (
        f"Hi {registration.attendee_name},\n\n"
        f"Event: {event.title}\nVenue: {event.venue or 'TBA'}\n"
        f"Starts: {event.starts_at.isoformat()} UTC\nStatus: {registration.status}\n"
        f"{extra}\n\n— GuildOps"
    )
    notification = Notification(
        registration_id=registration.id,
        type=kind,
        status="queued",
        subject=subjects.get(kind, f"GuildOps update: {event.title}"),
        body=body,
    )
    db.add(notification)
    db.flush()
    _deliver(db, notification, registration.attendee_email)
    return notification


def _deliver(db: Session, notification: Notification, to_email: str) -> None:
    if not settings.smtp_host:
        logger.info("[console email] to=%s subject=%s", to_email, notification.subject)
        notification.status = "sent"
        notification.sent_at = utcnow()
        db.flush()
        return
    try:
        message = EmailMessage()
        message["From"] = settings.smtp_from
        message["To"] = to_email
        message["Subject"] = notification.subject
        message.set_content(notification.body)
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as smtp:
            smtp.starttls()
            if settings.smtp_username and settings.smtp_password:
                smtp.login(settings.smtp_username, settings.smtp_password)
            smtp.send_message(message)
        notification.status = "sent"
        notification.sent_at = utcnow()
    except Exception as exc:  # keep the outbox row for retry/inspection
        notification.status = "failed"
        notification.error_message = str(exc)
    db.flush()
