from collections import defaultdict

from sqlalchemy.orm import Session

from app.models.node import Node
from app.models.request import Request
from app.models.viewpoint import Viewpoint
from app.services.validation.change import NodeChange
from app.services.validation.engine import validate_change

PARENT_FIELD = "_parent"


def build_node_changes(db: Session, request: Request) -> list[NodeChange]:
    """Translate a request's field-level items into per-node NodeChanges.

    All "add" items in a request are treated as building a single new node
    (one add operation per request) since RequestItem carries no client-side
    temp id to correlate multiple new nodes.
    """
    viewpoint = db.get(Viewpoint, request.viewpoint_id)
    changes: list[NodeChange] = []

    add_items = [i for i in request.items if i.action == "add"]
    if add_items:
        properties: dict[str, str] = {}
        parent_node_id = None
        for item in add_items:
            if item.field == PARENT_FIELD:
                parent_node_id = int(item.new_value)
            else:
                properties[item.field] = item.new_value
        changes.append(
            NodeChange(
                action="add",
                node_type_id=viewpoint.node_type_id,
                hierarchy_set_id=viewpoint.hierarchy_set_id
                if parent_node_id is not None
                else None,
                parent_node_id=parent_node_id,
                properties=properties,
            )
        )

    by_node: dict[int, list] = defaultdict(list)
    for item in request.items:
        if item.action in ("update", "move"):
            by_node[item.node_id].append(item)

    for node_id, node_items in by_node.items():
        node = db.get(Node, node_id)
        properties = {pv.property.name: pv.value for pv in node.property_values}
        parent_node_id = None
        is_move = False
        for item in node_items:
            if item.field == PARENT_FIELD:
                parent_node_id = int(item.new_value)
                is_move = True
            else:
                properties[item.field] = item.new_value
        changes.append(
            NodeChange(
                action="move" if is_move else "update",
                node_type_id=node.node_type_id,
                node_id=node_id,
                hierarchy_set_id=viewpoint.hierarchy_set_id if is_move else None,
                parent_node_id=parent_node_id,
                properties=properties,
            )
        )

    for item in request.items:
        if item.action == "delete":
            node = db.get(Node, item.node_id)
            changes.append(
                NodeChange(action="delete", node_type_id=node.node_type_id, node_id=node.id)
            )

    return changes


def validate_request(db: Session, request: Request) -> list[str]:
    errors: list[str] = []
    for change in build_node_changes(db, request):
        errors.extend(validate_change(db, change))
    return errors
