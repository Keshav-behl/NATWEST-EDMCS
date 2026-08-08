from sqlalchemy.orm import Session

from app.models.hierarchy_edge import HierarchyEdge
from app.models.hierarchy_set import HierarchySet
from app.models.node import Node


class HierarchyValidationError(Exception):
    def __init__(self, errors: list[str]):
        self.errors = errors
        super().__init__("; ".join(errors))


def get_ancestor_ids(db: Session, hierarchy_set_id: int, node_id: int) -> set[int]:
    """Walk parent edges upward from node_id within a hierarchy set, returning all ancestors."""
    ancestors: set[int] = set()
    current_id = node_id
    while True:
        edge = (
            db.query(HierarchyEdge)
            .filter(
                HierarchyEdge.hierarchy_set_id == hierarchy_set_id,
                HierarchyEdge.child_node_id == current_id,
            )
            .first()
        )
        if edge is None:
            break
        if edge.parent_node_id in ancestors:
            break
        ancestors.add(edge.parent_node_id)
        current_id = edge.parent_node_id
    return ancestors


def validate_new_edge(
    db: Session,
    hierarchy_set: HierarchySet,
    parent_node: Node,
    child_node: Node,
) -> None:
    errors: list[str] = []

    if parent_node.node_type_id != hierarchy_set.parent_node_type_id:
        errors.append(
            "Parent node's node type does not match the hierarchy set's parent node type"
        )
    if child_node.node_type_id != hierarchy_set.child_node_type_id:
        errors.append(
            "Child node's node type does not match the hierarchy set's child node type"
        )

    if parent_node.id == child_node.id:
        errors.append("A node cannot be its own parent")
    else:
        ancestors = get_ancestor_ids(db, hierarchy_set.id, parent_node.id)
        if child_node.id in ancestors:
            errors.append(
                "This edge would create a cycle: child node is an ancestor of the parent node"
            )

    existing_parent = (
        db.query(HierarchyEdge)
        .filter(
            HierarchyEdge.hierarchy_set_id == hierarchy_set.id,
            HierarchyEdge.child_node_id == child_node.id,
        )
        .first()
    )
    if existing_parent is not None:
        errors.append(
            "Child node already has a parent edge in this hierarchy set"
        )

    if errors:
        raise HierarchyValidationError(errors)
