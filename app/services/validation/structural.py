from sqlalchemy.orm import Session

from app.models.hierarchy_edge import HierarchyEdge
from app.models.hierarchy_set import HierarchySet
from app.models.node import Node
from app.services.hierarchy import get_ancestor_ids
from app.services.validation.change import NodeChange


def validate_structure(db: Session, change: NodeChange) -> list[str]:
    """Structural validations: no orphans, no cycles, parent/child node-type compatibility."""
    errors: list[str] = []

    if change.action in ("add", "move") and change.hierarchy_set_id is not None:
        hierarchy_set = db.get(HierarchySet, change.hierarchy_set_id)

        if change.node_type_id != hierarchy_set.child_node_type_id:
            errors.append(
                "Node type does not match the hierarchy set's child node type"
            )

        if change.parent_node_id is not None:
            parent = db.get(Node, change.parent_node_id)
            if parent.node_type_id != hierarchy_set.parent_node_type_id:
                errors.append(
                    "Parent node's node type does not match the hierarchy set's "
                    "parent node type"
                )

            if change.node_id is not None and parent.id == change.node_id:
                errors.append("A node cannot be its own parent")
            elif change.node_id is not None:
                ancestors = get_ancestor_ids(db, change.hierarchy_set_id, parent.id)
                if change.node_id in ancestors:
                    errors.append(
                        "This change would create a cycle: child node is an "
                        "ancestor of the proposed parent node"
                    )

    if change.action == "delete" and change.node_id is not None:
        has_children = (
            db.query(HierarchyEdge)
            .filter(HierarchyEdge.parent_node_id == change.node_id)
            .first()
            is not None
        )
        if has_children:
            errors.append(
                "Cannot delete a node that has children — it would orphan them"
            )

    return errors
