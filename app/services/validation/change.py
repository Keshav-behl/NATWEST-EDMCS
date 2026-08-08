from dataclasses import dataclass, field
from typing import Literal

Action = Literal["add", "update", "move", "delete"]


@dataclass
class NodeChange:
    """A proposed, not-yet-applied change to a single node.

    `properties` must be the full resulting property set after the change
    (callers merge partial updates onto existing values before validating),
    matching the convention used by app.services.node_validation.
    """

    action: Action
    node_type_id: int
    node_id: int | None = None
    hierarchy_set_id: int | None = None
    parent_node_id: int | None = None
    properties: dict[str, str] = field(default_factory=dict)
