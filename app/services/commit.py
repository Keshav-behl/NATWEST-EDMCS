from collections import defaultdict

from sqlalchemy.orm import Session

from app.models.hierarchy_edge import HierarchyEdge
from app.models.node import Node
from app.models.node_property_value import NodePropertyValue
from app.models.node_type import NodeType
from app.models.request import Request
from app.models.viewpoint import Viewpoint
from app.services.audit import append_audit_entry
from app.services.request_engine import PARENT_FIELD


def commit_request(db: Session, request: Request, actor: str, stage: int) -> None:
    """Apply all of a request's items to live data and log one audit entry per
    changed field. Runs inside the caller's transaction — on any exception the
    caller rolls back, undoing both the data changes and the approval decision.
    """
    viewpoint = db.get(Viewpoint, request.viewpoint_id)

    add_items = [i for i in request.items if i.action == "add"]
    if add_items:
        node_type = db.get(NodeType, viewpoint.node_type_id)
        properties_by_name = {p.name: p for p in node_type.properties}

        node = Node(node_type_id=viewpoint.node_type_id)
        db.add(node)
        db.flush()

        parent_node_id = None
        for item in add_items:
            if item.field == PARENT_FIELD:
                parent_node_id = int(item.new_value)
            else:
                prop = properties_by_name[item.field]
                db.add(
                    NodePropertyValue(
                        node_id=node.id, property_id=prop.id, value=item.new_value
                    )
                )
                append_audit_entry(
                    db,
                    request_id=request.id,
                    node_id=node.id,
                    field=item.field,
                    old_value=None,
                    new_value=item.new_value,
                    actor=actor,
                    stage=stage,
                )

        if parent_node_id is not None:
            db.add(
                HierarchyEdge(
                    hierarchy_set_id=viewpoint.hierarchy_set_id,
                    parent_node_id=parent_node_id,
                    child_node_id=node.id,
                )
            )
            db.flush()
            append_audit_entry(
                db,
                request_id=request.id,
                node_id=node.id,
                field=PARENT_FIELD,
                old_value=None,
                new_value=str(parent_node_id),
                actor=actor,
                stage=stage,
            )

    by_node: dict[int, list] = defaultdict(list)
    for item in request.items:
        if item.action in ("update", "move"):
            by_node[item.node_id].append(item)

    for node_id, items in by_node.items():
        node = db.get(Node, node_id)
        properties_by_name = {p.name: p for p in node.node_type.properties}
        existing_by_property_id = {pv.property_id: pv for pv in node.property_values}

        for item in items:
            if item.field == PARENT_FIELD:
                old_edge = (
                    db.query(HierarchyEdge)
                    .filter(
                        HierarchyEdge.hierarchy_set_id == viewpoint.hierarchy_set_id,
                        HierarchyEdge.child_node_id == node_id,
                    )
                    .first()
                )
                old_parent_id = old_edge.parent_node_id if old_edge is not None else None
                if old_edge is not None:
                    db.delete(old_edge)
                    db.flush()

                new_parent_id = int(item.new_value)
                db.add(
                    HierarchyEdge(
                        hierarchy_set_id=viewpoint.hierarchy_set_id,
                        parent_node_id=new_parent_id,
                        child_node_id=node_id,
                    )
                )
                db.flush()
                append_audit_entry(
                    db,
                    request_id=request.id,
                    node_id=node_id,
                    field=PARENT_FIELD,
                    old_value=str(old_parent_id) if old_parent_id is not None else None,
                    new_value=item.new_value,
                    actor=actor,
                    stage=stage,
                )
            else:
                prop = properties_by_name[item.field]
                existing = existing_by_property_id.get(prop.id)
                old_value = existing.value if existing is not None else None
                if existing is not None:
                    existing.value = item.new_value
                else:
                    db.add(
                        NodePropertyValue(
                            node_id=node_id, property_id=prop.id, value=item.new_value
                        )
                    )
                append_audit_entry(
                    db,
                    request_id=request.id,
                    node_id=node_id,
                    field=item.field,
                    old_value=old_value,
                    new_value=item.new_value,
                    actor=actor,
                    stage=stage,
                )

    for item in request.items:
        if item.action == "delete":
            node = db.get(Node, item.node_id)
            db.query(HierarchyEdge).filter(
                HierarchyEdge.child_node_id == node.id
            ).delete()
            append_audit_entry(
                db,
                request_id=request.id,
                node_id=node.id,
                field="_deleted",
                old_value=None,
                new_value="true",
                actor=actor,
                stage=stage,
            )
            db.delete(node)

    request.status = "committed"
