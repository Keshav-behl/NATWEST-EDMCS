from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.hierarchy_set import HierarchySet
from app.models.node_set import NodeSet
from app.models.node_type import NodeType
from app.models.viewpoint import Viewpoint
from app.schemas.viewpoint import (
    ViewpointCreate,
    ViewpointRead,
    ViewpointTree,
)
from app.services.tree import resolve_node_set_tree

router = APIRouter(prefix="/viewpoints", tags=["viewpoints"])


@router.post("", response_model=ViewpointRead, status_code=201)
def create_viewpoint(payload: ViewpointCreate, db: Session = Depends(get_db)):
    if db.get(NodeType, payload.node_type_id) is None:
        raise HTTPException(status_code=404, detail="Node type not found")
    if db.get(HierarchySet, payload.hierarchy_set_id) is None:
        raise HTTPException(status_code=404, detail="Hierarchy set not found")
    if db.get(NodeSet, payload.node_set_id) is None:
        raise HTTPException(status_code=404, detail="Node set not found")

    viewpoint = Viewpoint(
        node_type_id=payload.node_type_id,
        hierarchy_set_id=payload.hierarchy_set_id,
        node_set_id=payload.node_set_id,
        name=payload.name,
    )
    db.add(viewpoint)
    db.commit()
    db.refresh(viewpoint)
    return viewpoint


@router.get("", response_model=list[ViewpointRead])
def list_viewpoints(db: Session = Depends(get_db)):
    return db.query(Viewpoint).order_by(Viewpoint.id).all()


@router.get("/{viewpoint_id}/tree", response_model=ViewpointTree)
def get_viewpoint_tree(viewpoint_id: int, db: Session = Depends(get_db)):
    viewpoint = db.get(Viewpoint, viewpoint_id)
    if viewpoint is None:
        raise HTTPException(status_code=404, detail="Viewpoint not found")

    node_set = db.get(NodeSet, viewpoint.node_set_id)
    roots = resolve_node_set_tree(db, node_set)
    return ViewpointTree(viewpoint_id=viewpoint.id, roots=roots)
