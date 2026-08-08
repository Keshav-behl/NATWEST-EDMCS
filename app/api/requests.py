from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.request import Request
from app.models.request_item import RequestItem
from app.models.viewpoint import Viewpoint
from app.schemas.request import (
    RequestCreate,
    RequestItemCreate,
    RequestItemRead,
    RequestRead,
)
from app.schemas.request import ApprovalDecisionRequest
from app.schemas.validation import ValidationResult
from app.services.approval import (
    get_current_stage_approval,
    has_remaining_pending_stage,
    instantiate_approval_chain,
    record_decision,
)
from app.services.commit import commit_request
from app.services.permissions import get_request_application_id, user_has_role
from app.services.request_engine import validate_request

router = APIRouter(prefix="/requests", tags=["requests"])


@router.post("", response_model=RequestRead, status_code=201)
def create_request(payload: RequestCreate, db: Session = Depends(get_db)):
    if db.get(Viewpoint, payload.viewpoint_id) is None:
        raise HTTPException(status_code=404, detail="Viewpoint not found")

    request = Request(
        viewpoint_id=payload.viewpoint_id,
        created_by=payload.created_by,
        status="draft",
    )
    db.add(request)
    db.commit()
    db.refresh(request)
    return request


@router.get("", response_model=list[RequestRead])
def list_requests(db: Session = Depends(get_db)):
    return db.query(Request).order_by(Request.id).all()


@router.get("/{request_id}", response_model=RequestRead)
def get_request(request_id: int, db: Session = Depends(get_db)):
    request = db.get(Request, request_id)
    if request is None:
        raise HTTPException(status_code=404, detail="Request not found")
    return request


@router.post("/{request_id}/items", response_model=RequestItemRead, status_code=201)
def add_request_item(
    request_id: int, payload: RequestItemCreate, db: Session = Depends(get_db)
):
    request = db.get(Request, request_id)
    if request is None:
        raise HTTPException(status_code=404, detail="Request not found")
    if request.status != "draft":
        raise HTTPException(
            status_code=409, detail="Items can only be added to a draft request"
        )

    item = RequestItem(
        request_id=request_id,
        action=payload.action,
        node_id=payload.node_id,
        field=payload.field,
        old_value=payload.old_value,
        new_value=payload.new_value,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.get("/{request_id}/items", response_model=list[RequestItemRead])
def list_request_items(request_id: int, db: Session = Depends(get_db)):
    request = db.get(Request, request_id)
    if request is None:
        raise HTTPException(status_code=404, detail="Request not found")
    return request.items


@router.post("/{request_id}/validate", response_model=ValidationResult)
def validate_request_endpoint(request_id: int, db: Session = Depends(get_db)):
    request = db.get(Request, request_id)
    if request is None:
        raise HTTPException(status_code=404, detail="Request not found")

    errors = validate_request(db, request)
    return ValidationResult(valid=len(errors) == 0, errors=errors)


@router.post("/{request_id}/submit", response_model=RequestRead)
def submit_request(request_id: int, db: Session = Depends(get_db)):
    request = db.get(Request, request_id)
    if request is None:
        raise HTTPException(status_code=404, detail="Request not found")
    if request.status != "draft":
        raise HTTPException(status_code=409, detail="Only a draft request can be submitted")

    errors = validate_request(db, request)
    if errors:
        raise HTTPException(status_code=422, detail=errors)

    request.status = "submitted"
    instantiate_approval_chain(db, request)
    db.commit()
    db.refresh(request)
    return request


@router.post("/{request_id}/approve", response_model=RequestRead)
def approve_request(
    request_id: int, payload: ApprovalDecisionRequest, db: Session = Depends(get_db)
):
    request = db.get(Request, request_id)
    if request is None:
        raise HTTPException(status_code=404, detail="Request not found")
    if request.status != "submitted":
        raise HTTPException(
            status_code=409, detail="Only a submitted request can be approved"
        )
    if payload.user_id == request.created_by:
        raise HTTPException(
            status_code=403, detail="A requester cannot approve their own request"
        )

    application_id = get_request_application_id(db, request)
    if not user_has_role(
        db, payload.user_id, "approver", application_id
    ) and not user_has_role(db, payload.user_id, "admin", application_id):
        raise HTTPException(status_code=403, detail="User is not an approver for this scope")

    approval = get_current_stage_approval(db, request)
    if approval is None:
        raise HTTPException(status_code=409, detail="No pending approval stage")

    record_decision(db, approval, payload.user_id, "approved")

    if not has_remaining_pending_stage(db, request):
        try:
            commit_request(db, request, payload.user_id, approval.stage)
        except Exception:
            db.rollback()
            raise HTTPException(
                status_code=500,
                detail="Commit failed; the approval was not recorded",
            )

    db.commit()
    db.refresh(request)
    return request


@router.post("/{request_id}/reject", response_model=RequestRead)
def reject_request(
    request_id: int, payload: ApprovalDecisionRequest, db: Session = Depends(get_db)
):
    request = db.get(Request, request_id)
    if request is None:
        raise HTTPException(status_code=404, detail="Request not found")
    if request.status != "submitted":
        raise HTTPException(
            status_code=409, detail="Only a submitted request can be rejected"
        )
    if payload.user_id == request.created_by:
        raise HTTPException(
            status_code=403, detail="A requester cannot reject their own request"
        )

    application_id = get_request_application_id(db, request)
    if not user_has_role(
        db, payload.user_id, "approver", application_id
    ) and not user_has_role(db, payload.user_id, "admin", application_id):
        raise HTTPException(status_code=403, detail="User is not an approver for this scope")

    approval = get_current_stage_approval(db, request)
    if approval is None:
        raise HTTPException(status_code=409, detail="No pending approval stage")

    record_decision(db, approval, payload.user_id, "rejected")
    request.status = "rejected"

    db.commit()
    db.refresh(request)
    return request
