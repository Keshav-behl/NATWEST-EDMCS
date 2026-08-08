from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.approval import Approval, ApprovalPolicy
from app.models.request import Request
from app.models.viewpoint import Viewpoint


def instantiate_approval_chain(db: Session, request: Request) -> None:
    viewpoint = db.get(Viewpoint, request.viewpoint_id)
    policy = (
        db.query(ApprovalPolicy)
        .filter(ApprovalPolicy.node_type_id == viewpoint.node_type_id)
        .first()
    )
    stages = policy.stages if policy is not None else 1
    for stage in range(1, stages + 1):
        db.add(Approval(request_id=request.id, stage=stage, decision="pending"))


def get_current_stage_approval(db: Session, request: Request) -> Approval | None:
    return (
        db.query(Approval)
        .filter(Approval.request_id == request.id, Approval.decision == "pending")
        .order_by(Approval.stage)
        .first()
    )


def has_remaining_pending_stage(db: Session, request: Request) -> bool:
    return get_current_stage_approval(db, request) is not None


def record_decision(
    db: Session, approval: Approval, user_id: str, decision: str
) -> None:
    approval.decision = decision
    approval.approver_user_id = user_id
    approval.decided_at = datetime.now(timezone.utc)
    db.flush()
