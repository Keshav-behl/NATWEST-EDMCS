from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.dimension import Dimension
from app.models.hierarchy_edge import HierarchyEdge
from app.models.hierarchy_set import HierarchySet
from app.models.node import Node
from app.models.node_type import NodeType
from app.schemas.hierarchy import (
    HierarchyEdgeCreate,
    HierarchyEdgeRead,
    HierarchySetCreate,
    HierarchySetRead,
)
from app.services.hierarchy import HierarchyValidationError, validate_new_edge

router = APIRouter(prefix="/hierarchy-sets", tags=["hierarchy-sets"])


@router.post("", response_model=HierarchySetRead, status_code=201)
def create_hierarchy_set(payload: HierarchySetCreate, db: Session = Depends(get_db)):
    if db.get(Dimension, payload.dimension_id) is None:
        raise HTTPException(status_code=404, detail="Dimension not found")
    if db.get(NodeType, payload.parent_node_type_id) is None:
        raise HTTPException(status_code=404, detail="Parent node type not found")
    if db.get(NodeType, payload.child_node_type_id) is None:
        raise HTTPException(status_code=404, detail="Child node type not found")

    hierarchy_set = HierarchySet(
        dimension_id=payload.dimension_id,
        name=payload.name,
        parent_node_type_id=payload.parent_node_type_id,
        child_node_type_id=payload.child_node_type_id,
        max_depth=payload.max_depth,
    )
    db.add(hierarchy_set)
    db.commit()
    db.refresh(hierarchy_set)
    return hierarchy_set


@router.get("", response_model=list[HierarchySetRead])
def list_hierarchy_sets(db: Session = Depends(get_db)):
    return db.query(HierarchySet).order_by(HierarchySet.id).all()


@router.post(
    "/{hierarchy_set_id}/edges", response_model=HierarchyEdgeRead, status_code=201
)
def create_edge(
    hierarchy_set_id: int, payload: HierarchyEdgeCreate, db: Session = Depends(get_db)
):
    hierarchy_set = db.get(HierarchySet, hierarchy_set_id)
    if hierarchy_set is None:
        raise HTTPException(status_code=404, detail="Hierarchy set not found")

    parent_node = db.get(Node, payload.parent_node_id)
    if parent_node is None:
        raise HTTPException(status_code=404, detail="Parent node not found")
    child_node = db.get(Node, payload.child_node_id)
    if child_node is None:
        raise HTTPException(status_code=404, detail="Child node not found")

    try:
        validate_new_edge(db, hierarchy_set, parent_node, child_node)
    except HierarchyValidationError as exc:
        raise HTTPException(status_code=422, detail=exc.errors)

    edge = HierarchyEdge(
        hierarchy_set_id=hierarchy_set_id,
        parent_node_id=payload.parent_node_id,
        child_node_id=payload.child_node_id,
    )
    db.add(edge)
    db.commit()
    db.refresh(edge)
    return edge


@router.delete("/{hierarchy_set_id}/edges/{edge_id}", status_code=204)
def delete_edge(hierarchy_set_id: int, edge_id: int, db: Session = Depends(get_db)):
    edge = (
        db.query(HierarchyEdge)
        .filter(
            HierarchyEdge.id == edge_id,
            HierarchyEdge.hierarchy_set_id == hierarchy_set_id,
        )
        .first()
    )
    if edge is None:
        raise HTTPException(status_code=404, detail="Edge not found")
    db.delete(edge)
    db.commit()
    return None
