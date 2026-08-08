from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.dimension import Dimension
from app.models.node_type import NodeType
from app.schemas.node_type import NodeTypeCreate, NodeTypeRead

router = APIRouter(prefix="/node-types", tags=["node-types"])


@router.post("", response_model=NodeTypeRead, status_code=201)
def create_node_type(payload: NodeTypeCreate, db: Session = Depends(get_db)):
    dimension = db.get(Dimension, payload.dimension_id)
    if dimension is None:
        raise HTTPException(status_code=404, detail="Dimension not found")

    node_type = NodeType(dimension_id=payload.dimension_id, name=payload.name)
    db.add(node_type)
    db.commit()
    db.refresh(node_type)
    return node_type


@router.get("", response_model=list[NodeTypeRead])
def list_node_types(db: Session = Depends(get_db)):
    return db.query(NodeType).order_by(NodeType.id).all()
