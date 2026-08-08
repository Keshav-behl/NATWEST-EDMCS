from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.approval import Approval, ApprovalPolicy
from app.models.node_type import NodeType
from app.models.request import Request
from app.schemas.role import ApprovalPolicyCreate, ApprovalPolicyRead, ApprovalRead

router = APIRouter(tags=["approval-policies"])


@router.post("/approval-policies", response_model=ApprovalPolicyRead, status_code=201)
def create_approval_policy(payload: ApprovalPolicyCreate, db: Session = Depends(get_db)):
    if db.get(NodeType, payload.node_type_id) is None:
        raise HTTPException(status_code=404, detail="Node type not found")
    existing = (
        db.query(ApprovalPolicy)
        .filter(ApprovalPolicy.node_type_id == payload.node_type_id)
        .first()
    )
    if existing is not None:
        raise HTTPException(
            status_code=409, detail="An approval policy already exists for this node type"
        )

    policy = ApprovalPolicy(node_type_id=payload.node_type_id, stages=payload.stages)
    db.add(policy)
    db.commit()
    db.refresh(policy)
    return policy


@router.get("/approval-policies", response_model=list[ApprovalPolicyRead])
def list_approval_policies(db: Session = Depends(get_db)):
    return db.query(ApprovalPolicy).order_by(ApprovalPolicy.id).all()


approvals_router = APIRouter(prefix="/requests", tags=["approvals"])


@approvals_router.get("/{request_id}/approvals", response_model=list[ApprovalRead])
def list_approvals(request_id: int, db: Session = Depends(get_db)):
    if db.get(Request, request_id) is None:
        raise HTTPException(status_code=404, detail="Request not found")
    return (
        db.query(Approval)
        .filter(Approval.request_id == request_id)
        .order_by(Approval.stage)
        .all()
    )
