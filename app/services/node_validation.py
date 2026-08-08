import re

from sqlalchemy.orm import Session

from app.models.node import Node
from app.models.node_property_value import NodePropertyValue
from app.models.node_type import NodeType
from app.models.property import Property


class NodeValidationError(Exception):
    def __init__(self, errors: list[str]):
        self.errors = errors
        super().__init__("; ".join(errors))


def validate_property_values(
    db: Session,
    node_type: NodeType,
    values_by_name: dict[str, str],
    exclude_node_id: int | None = None,
) -> None:
    """Validate a name->value mapping against a node type's property definitions.

    Enforces: required, regex, allowed_values, unique_in_dimension.
    Raises NodeValidationError if any rule fails.
    """
    errors: list[str] = []
    properties_by_name = {p.name: p for p in node_type.properties}

    for name in values_by_name:
        if name not in properties_by_name:
            errors.append(
                f"Property '{name}' is not defined on node type '{node_type.name}'"
            )

    for prop in node_type.properties:
        value = values_by_name.get(prop.name)

        if prop.required and (value is None or value == ""):
            errors.append(f"Property '{prop.name}' is required")
            continue

        if value is None:
            continue

        if prop.regex and not re.match(prop.regex, value):
            errors.append(f"Property '{prop.name}' does not match required format")

        if prop.allowed_values and value not in prop.allowed_values:
            errors.append(
                f"Property '{prop.name}' value '{value}' is not an allowed value"
            )

        if prop.unique_in_dimension:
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
            if exclude_node_id is not None:
                query = query.filter(NodePropertyValue.node_id != exclude_node_id)
            if query.first() is not None:
                errors.append(
                    f"Property '{prop.name}' value '{value}' must be unique in dimension"
                )

    if errors:
        raise NodeValidationError(errors)
