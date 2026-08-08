import re
from abc import ABC, abstractmethod

from sqlalchemy.orm import Session

from app.models.hierarchy_edge import HierarchyEdge
from app.models.hierarchy_set import HierarchySet
from app.models.node import Node
from app.models.node_property_value import NodePropertyValue
from app.models.node_type import NodeType
from app.models.property import Property
from app.services.hierarchy import get_ancestor_ids
from app.services.validation.change import NodeChange


class ValidationRule(ABC):
    code: str

    @abstractmethod
    def check(self, db: Session, change: NodeChange) -> list[str]:
        raise NotImplementedError


class RequiredPropertyRule(ValidationRule):
    code = "required_property"

    def check(self, db: Session, change: NodeChange) -> list[str]:
        if change.action == "delete":
            return []
        node_type = db.get(NodeType, change.node_type_id)
        errors = []
        for prop in node_type.properties:
            value = change.properties.get(prop.name)
            if prop.required and (value is None or value == ""):
                errors.append(f"Property '{prop.name}' is required")
        return errors


class RegexFormatRule(ValidationRule):
    code = "regex_format"

    def check(self, db: Session, change: NodeChange) -> list[str]:
        if change.action == "delete":
            return []
        node_type = db.get(NodeType, change.node_type_id)
        errors = []
        for prop in node_type.properties:
            value = change.properties.get(prop.name)
            if value is not None and prop.regex and not re.match(prop.regex, value):
                errors.append(f"Property '{prop.name}' does not match required format")
        return errors


class AllowedValuesRule(ValidationRule):
    code = "allowed_values"

    def check(self, db: Session, change: NodeChange) -> list[str]:
        if change.action == "delete":
            return []
        node_type = db.get(NodeType, change.node_type_id)
        errors = []
        for prop in node_type.properties:
            value = change.properties.get(prop.name)
            if value is not None and prop.allowed_values and value not in prop.allowed_values:
                errors.append(
                    f"Property '{prop.name}' value '{value}' is not an allowed value"
                )
        return errors


class UniqueInDimensionRule(ValidationRule):
    code = "unique_in_dimension"

    def check(self, db: Session, change: NodeChange) -> list[str]:
        if change.action == "delete":
            return []
        node_type = db.get(NodeType, change.node_type_id)
        errors = []
        for prop in node_type.properties:
            if not prop.unique_in_dimension:
                continue
            value = change.properties.get(prop.name)
            if value is None:
                continue

            query = (
                db.query(NodePropertyValue)
                .join(Property, NodePropertyValue.property_id == Property.id)
                .join(Node, NodePropertyValue.node_id == Node.id)
                .join(NodeType, Node.node_type_id == NodeType.id)
                .filter(
                    NodeType.dimension_id == node_type.dimension_id,
                    Property.name == prop.name,
                    Property.unique_in_dimension.is_(True),
                    NodePropertyValue.value == value,
                )
            )
            if change.node_id is not None:
                query = query.filter(NodePropertyValue.node_id != change.node_id)
            if query.first() is not None:
                errors.append(
                    f"Property '{prop.name}' value '{value}' must be unique in dimension"
                )
        return errors


class LeafOnlyRule(ValidationRule):
    code = "leaf_only"

    def check(self, db: Session, change: NodeChange) -> list[str]:
        if change.action == "delete":
            return []
        node_type = db.get(NodeType, change.node_type_id)
        errors = []
        for prop in node_type.properties:
            if not prop.leaf_only:
                continue
            value = change.properties.get(prop.name)
            if value is None or value.lower() != "true":
                continue
            if change.node_id is None or change.hierarchy_set_id is None:
                continue
            has_children = (
                db.query(HierarchyEdge)
                .filter(
                    HierarchyEdge.hierarchy_set_id == change.hierarchy_set_id,
                    HierarchyEdge.parent_node_id == change.node_id,
                )
                .first()
                is not None
            )
            if has_children:
                errors.append(
                    f"Property '{prop.name}' can only be true on leaf nodes (no children)"
                )
        return errors


class InactiveNoNewChildrenRule(ValidationRule):
    code = "inactive_no_new_children"

    def check(self, db: Session, change: NodeChange) -> list[str]:
        if change.action not in ("add", "move"):
            return []
        if change.parent_node_id is None:
            return []
        parent = db.get(Node, change.parent_node_id)
        if parent is not None and not parent.active:
            return ["Inactive nodes cannot gain new children"]
        return []


class MaxHierarchyDepthRule(ValidationRule):
    code = "max_hierarchy_depth"

    def check(self, db: Session, change: NodeChange) -> list[str]:
        if change.action not in ("add", "move"):
            return []
        if change.parent_node_id is None or change.hierarchy_set_id is None:
            return []
        hierarchy_set = db.get(HierarchySet, change.hierarchy_set_id)
        if hierarchy_set.max_depth is None:
            return []

        ancestors = get_ancestor_ids(db, change.hierarchy_set_id, change.parent_node_id)
        new_node_depth = len(ancestors) + 2  # parent's depth (len(ancestors)+1) + 1
        if new_node_depth > hierarchy_set.max_depth:
            return [
                f"Hierarchy depth {new_node_depth} exceeds max depth "
                f"{hierarchy_set.max_depth} for this hierarchy set"
            ]
        return []


class NoDuplicateSiblingNamesRule(ValidationRule):
    code = "no_duplicate_sibling_names"

    def check(self, db: Session, change: NodeChange) -> list[str]:
        if change.action == "delete":
            return []
        if change.parent_node_id is None or change.hierarchy_set_id is None:
            return []
        name = change.properties.get("name")
        if name is None:
            return []

        sibling_edges = (
            db.query(HierarchyEdge)
            .filter(
                HierarchyEdge.hierarchy_set_id == change.hierarchy_set_id,
                HierarchyEdge.parent_node_id == change.parent_node_id,
            )
            .all()
        )
        for edge in sibling_edges:
            if change.node_id is not None and edge.child_node_id == change.node_id:
                continue
            sibling = db.get(Node, edge.child_node_id)
            sibling_name = next(
                (pv.value for pv in sibling.property_values if pv.property.name == "name"),
                None,
            )
            if sibling_name == name:
                return [f"Duplicate sibling name '{name}' under the same parent"]
        return []


CUSTOM_RULES: list[ValidationRule] = [
    RequiredPropertyRule(),
    RegexFormatRule(),
    AllowedValuesRule(),
    UniqueInDimensionRule(),
    LeafOnlyRule(),
    InactiveNoNewChildrenRule(),
    MaxHierarchyDepthRule(),
    NoDuplicateSiblingNamesRule(),
]
