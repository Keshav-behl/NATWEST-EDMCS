import re

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.node_type import NodeType
from app.models.property import Property
from app.schemas.property import PropertyCreate, PropertyRead

router = APIRouter(prefix="/properties", tags=["properties"])


@router.post("", response_model=PropertyRead, status_code=201)
def create_property(payload: PropertyCreate, db: Session = Depends(get_db)):
    node_type = db.get(NodeType, payload.node_type_id)
    if node_type is None:
        raise HTTPException(status_code=404, detail="Node type not found")

    if payload.regex is not None:
        try:
            re.compile(payload.regex)
        except re.error:
            raise HTTPException(status_code=400, detail="Invalid regex")

    property_ = Property(
        node_type_id=payload.node_type_id,
        name=payload.name,
        data_type=payload.data_type,
        required=payload.required,
        unique_in_dimension=payload.unique_in_dimension,
        regex=payload.regex,
        allowed_values=payload.allowed_values,
        leaf_only=payload.leaf_only,
    )
    db.add(property_)
    db.commit()
    db.refresh(property_)
    return property_


@router.get("", response_model=list[PropertyRead])
def list_properties(db: Session = Depends(get_db)):
    return db.query(Property).order_by(Property.id).all()
