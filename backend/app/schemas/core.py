import re
from datetime import datetime, timezone

from pydantic import BaseModel, Field, field_validator

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _validate_email(value: str) -> str:
    value = value.strip().lower()
    if not _EMAIL_RE.match(value):
        raise ValueError("Invalid email address")
    return value


def _to_naive_utc(value: datetime) -> datetime:
    if value.tzinfo is not None:
        return value.astimezone(timezone.utc).replace(tzinfo=None)
    return value


class LoginRequest(BaseModel):
    email: str
    password: str

    _email = field_validator("email")(_validate_email)


class UserOut(BaseModel):
    id: int
    name: str
    email: str
    role: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class EventCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str = ""
    topic: str = ""
    venue: str = ""
    starts_at: datetime
    ends_at: datetime
    capacity: int = Field(gt=0)
    approval_required: bool = False

    _starts = field_validator("starts_at")(_to_naive_utc)
    _ends = field_validator("ends_at")(_to_naive_utc)


class EventUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=200)
    description: str | None = None
    topic: str | None = None
    venue: str | None = None
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    capacity: int | None = Field(default=None, gt=0)
    approval_required: bool | None = None

    @field_validator("starts_at", "ends_at")
    @classmethod
    def _naive(cls, value):
        return _to_naive_utc(value) if value is not None else value


class EventOut(BaseModel):
    id: int
    title: str
    description: str
    topic: str
    venue: str
    starts_at: datetime
    ends_at: datetime
    capacity: int
    approval_required: bool
    status: str
    confirmed_count: int = 0
    waitlisted_count: int = 0
    seats_left: int = 0


class RegistrationCreate(BaseModel):
    attendee_name: str = Field(min_length=2, max_length=160)
    attendee_email: str

    _email = field_validator("attendee_email")(_validate_email)


class RegistrationOut(BaseModel):
    id: int
    event_id: int
    attendee_name: str
    attendee_email: str
    status: str
    waitlist_position: int | None = None
    registered_at: datetime
    # Returned only once, at confirmation/promotion time. Only the hash is stored.
    qr_token: str | None = None
    qr_svg: str | None = None
    message: str | None = None


class CheckInRequest(BaseModel):
    qr_token: str | None = None
    registration_id: int | None = None


class CheckInOut(BaseModel):
    registration_id: int
    attendee_name: str
    attendee_email: str
    event_id: int
    status: str  # checked_in | already_checked_in
    checked_in_at: datetime
    method: str


class AttendanceOut(BaseModel):
    registration_id: int
    attendee_name: str
    attendee_email: str
    registration_status: str
    checked_in: bool
    checked_in_at: datetime | None = None
    method: str | None = None


class KpiOut(BaseModel):
    event_id: int
    capacity: int
    registered: int
    confirmed: int
    waitlisted: int
    pending_approval: int
    cancelled: int
    attended: int
    no_shows: int
    conversion_rate: float
    no_show_rate: float
    waitlist_promotion_rate: float


class CertificateEligibleOut(BaseModel):
    registration_id: int
    attendee_name: str
    attendee_email: str
    checked_in_at: datetime


class AuditLogOut(BaseModel):
    id: int
    entity_type: str
    entity_id: int
    action: str
    actor: str
    previous_status: str | None
    new_status: str | None
    created_at: datetime
