from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.hierarchy_set import HierarchySet
from app.models.node import Node
from app.models.node_set import NodeSet
from app.schemas.viewpoint import NodeSetCreate, NodeSetRead

router = APIRouter(prefix="/node-sets", tags=["node-sets"])


@router.post("", response_model=NodeSetRead, status_code=201)
def create_node_set(payload: NodeSetCreate, db: Session = Depends(get_db)):
    if db.get(HierarchySet, payload.hierarchy_set_id) is None:
        raise HTTPException(status_code=404, detail="Hierarchy set not found")
    if payload.root_node_id is not None and db.get(Node, payload.root_node_id) is None:
        raise HTTPException(status_code=404, detail="Root node not found")

    node_set = NodeSet(
        hierarchy_set_id=payload.hierarchy_set_id,
        root_node_id=payload.root_node_id,
        include_subtree=payload.include_subtree,
    )
    db.add(node_set)
    db.commit()
    db.refresh(node_set)
    return node_set


@router.get("", response_model=list[NodeSetRead])
def list_node_sets(db: Session = Depends(get_db)):
    return db.query(NodeSet).order_by(NodeSet.id).all()
