from datetime import datetime

from pydantic import BaseModel, ConfigDict


class AuditLogRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    request_id: int
    node_id: int | None
    field: str | None
    old_value: str | None
    new_value: str | None
    actor: str
    stage: int
    timestamp: datetime
    entry_hash: str
    prev_hash: str | None


class AuditVerifyResult(BaseModel):
    valid: bool
    broken_at_id: int | None
    reason: str | None
