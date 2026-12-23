import json

from sqlalchemy.orm import Session

from ..models import AuditLog


def record_audit(
    db: Session,
    *,
    entity_type: str,
    entity_id: int,
    action: str,
    actor: str = "system",
    previous_status: str | None = None,
    new_status: str | None = None,
    metadata: dict | None = None,
) -> AuditLog:
    """BR-08: every status change is written to the audit log."""
    entry = AuditLog(
        entity_type=entity_type,
        entity_id=entity_id,
        action=action,
        actor=actor,
        previous_status=previous_status,
        new_status=new_status,
        metadata_json=json.dumps(metadata or {}),
    )
    db.add(entry)
    db.flush()
    return entry
