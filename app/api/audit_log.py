from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.audit_log import AuditLog
from app.schemas.audit_log import AuditLogRead, AuditVerifyResult
from app.services.audit import verify_audit_chain

router = APIRouter(prefix="/audit-log", tags=["audit-log"])


@router.get("", response_model=list[AuditLogRead])
def list_audit_log(node_id: int | None = None, db: Session = Depends(get_db)):
    query = db.query(AuditLog).order_by(AuditLog.id)
    if node_id is not None:
        query = query.filter(AuditLog.node_id == node_id)
    return query.all()


@router.get("/verify", response_model=AuditVerifyResult)
def verify(db: Session = Depends(get_db)):
    return AuditVerifyResult(**verify_audit_chain(db))
