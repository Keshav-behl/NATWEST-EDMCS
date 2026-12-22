import hashlib
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog


def _entry_payload(
    entry_id: int,
    request_id: int,
    node_id: int | None,
    field: str | None,
    old_value: str | None,
    new_value: str | None,
    actor: str,
    stage: int,
    timestamp: datetime,
    prev_hash: str | None,
) -> str:
    return "|".join(
        str(part)
        for part in (
            entry_id,
            request_id,
            node_id,
            field,
            old_value,
            new_value,
            actor,
            stage,
            # Hash in UTC: the DB returns the session timezone, which may not be UTC.
            timestamp.astimezone(timezone.utc).isoformat(),
            prev_hash,
        )
    )


def _compute_entry_hash(entry: AuditLog, prev_hash: str | None) -> str:
    payload = _entry_payload(
        entry.id,
        entry.request_id,
        entry.node_id,
        entry.field,
        entry.old_value,
        entry.new_value,
        entry.actor,
        entry.stage,
        entry.timestamp,
        prev_hash,
    )
    return hashlib.sha256(payload.encode()).hexdigest()


def append_audit_entry(
    db: Session,
    *,
    request_id: int,
    node_id: int | None,
    field: str | None,
    old_value: str | None,
    new_value: str | None,
    actor: str,
    stage: int,
) -> AuditLog:
    last = db.query(AuditLog).order_by(AuditLog.id.desc()).first()
    prev_hash = last.entry_hash if last is not None else None

    entry = AuditLog(
        request_id=request_id,
        node_id=node_id,
        field=field,
        old_value=old_value,
        new_value=new_value,
        actor=actor,
        stage=stage,
        timestamp=datetime.now(timezone.utc),
        prev_hash=prev_hash,
        entry_hash="",
    )
    db.add(entry)
    db.flush()

    entry.entry_hash = _compute_entry_hash(entry, prev_hash)
    db.flush()
    return entry


def verify_audit_chain(db: Session) -> dict:
    rows = db.query(AuditLog).order_by(AuditLog.id).all()
    prev_hash = None
    for row in rows:
        if row.prev_hash != prev_hash:
            return {
                "valid": False,
                "broken_at_id": row.id,
                "reason": "prev_hash does not match the preceding entry's hash",
            }
        expected = _compute_entry_hash(row, prev_hash)
        if expected != row.entry_hash:
            return {
                "valid": False,
                "broken_at_id": row.id,
                "reason": "entry_hash does not match this row's content (tampered)",
            }
        prev_hash = row.entry_hash
    return {"valid": True, "broken_at_id": None, "reason": None}
