from datetime import datetime

from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog
from app.models.hierarchy_edge import HierarchyEdge
from app.models.node import Node
from app.services.request_engine import PARENT_FIELD


def _node_summary(node: Node) -> dict:
    return {
        "id": node.id,
        "node_type_id": node.node_type_id,
        "active": node.active,
        "properties": {
            pv.property.name: pv.value for pv in node.property_values if pv.value is not None
        },
    }


def _edge_summary(edge: HierarchyEdge) -> dict:
    return {
        "id": edge.id,
        "hierarchy_set_id": edge.hierarchy_set_id,
        "parent_node_id": edge.parent_node_id,
        "child_node_id": edge.child_node_id,
    }


def full_extract(db: Session) -> dict:
    nodes = db.query(Node).order_by(Node.id).all()
    edges = db.query(HierarchyEdge).order_by(HierarchyEdge.id).all()
    return {
        "nodes": [_node_summary(n) for n in nodes],
        "edges": [_edge_summary(e) for e in edges],
    }


def incremental_extract(db: Session, since: datetime) -> dict:
    changed_entries = db.query(AuditLog).filter(AuditLog.timestamp > since).all()

    changed_node_ids: set[int] = set()
    deleted_node_ids: set[int] = set()
    parent_changed_node_ids: set[int] = set()
    for entry in changed_entries:
        if entry.node_id is None:
            continue
        if entry.field == "_deleted":
            deleted_node_ids.add(entry.node_id)
            continue
        changed_node_ids.add(entry.node_id)
        if entry.field == PARENT_FIELD:
            parent_changed_node_ids.add(entry.node_id)

    changed_node_ids -= deleted_node_ids

    nodes = (
        db.query(Node).filter(Node.id.in_(changed_node_ids)).order_by(Node.id).all()
        if changed_node_ids
        else []
    )
    edges = (
        db.query(HierarchyEdge)
        .filter(HierarchyEdge.child_node_id.in_(parent_changed_node_ids))
        .order_by(HierarchyEdge.id)
        .all()
        if parent_changed_node_ids
        else []
    )

    return {
        "since": since,
        "nodes": [_node_summary(n) for n in nodes],
        "edges": [_edge_summary(e) for e in edges],
        "deleted_node_ids": sorted(deleted_node_ids),
    }
