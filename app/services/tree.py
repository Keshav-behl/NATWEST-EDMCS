from sqlalchemy.orm import Session

from app.models.hierarchy_edge import HierarchyEdge
from app.models.node import Node
from app.models.node_set import NodeSet


def _node_properties(node: Node) -> dict[str, str]:
    return {
        pv.property.name: pv.value for pv in node.property_values if pv.value is not None
    }


def build_tree(db: Session, hierarchy_set_id: int, node_id: int) -> dict:
    node = db.get(Node, node_id)
    child_edges = (
        db.query(HierarchyEdge)
        .filter(
            HierarchyEdge.hierarchy_set_id == hierarchy_set_id,
            HierarchyEdge.parent_node_id == node_id,
        )
        .all()
    )
    return {
        "id": node.id,
        "properties": _node_properties(node),
        "children": [
            build_tree(db, hierarchy_set_id, edge.child_node_id) for edge in child_edges
        ],
    }


def get_root_node_ids(db: Session, hierarchy_set_id: int) -> list[int]:
    edges = (
        db.query(HierarchyEdge)
        .filter(HierarchyEdge.hierarchy_set_id == hierarchy_set_id)
        .all()
    )
    parent_ids = {e.parent_node_id for e in edges}
    child_ids = {e.child_node_id for e in edges}
    return sorted(parent_ids - child_ids)


def resolve_node_set_tree(db: Session, node_set: NodeSet) -> list[dict]:
    """Resolve a NodeSet's scope into a list of root-level trees."""
    if node_set.root_node_id is None:
        root_ids = get_root_node_ids(db, node_set.hierarchy_set_id)
        return [build_tree(db, node_set.hierarchy_set_id, rid) for rid in root_ids]

    if node_set.include_subtree:
        return [build_tree(db, node_set.hierarchy_set_id, node_set.root_node_id)]

    node = db.get(Node, node_set.root_node_id)
    return [{"id": node.id, "properties": _node_properties(node), "children": []}]
