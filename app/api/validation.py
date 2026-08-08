from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.validation import NodeChangeSchema, ValidationResult
from app.services.validation.change import NodeChange
from app.services.validation.engine import validate_change

router = APIRouter(tags=["validation"])


@router.post("/validate", response_model=ValidationResult)
def validate(payload: NodeChangeSchema, db: Session = Depends(get_db)):
    """Dry-run validation against a synthetic change payload.

    Phase 7 wires /requests/{id}/validate to build this same NodeChange
    from real RequestItems and call the same engine.
    """
    change = NodeChange(
        action=payload.action,
        node_type_id=payload.node_type_id,
        node_id=payload.node_id,
        hierarchy_set_id=payload.hierarchy_set_id,
        parent_node_id=payload.parent_node_id,
        properties=payload.properties,
    )
    errors = validate_change(db, change)
    return ValidationResult(valid=len(errors) == 0, errors=errors)
