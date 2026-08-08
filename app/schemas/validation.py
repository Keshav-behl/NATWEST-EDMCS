from typing import Literal

from pydantic import BaseModel


class NodeChangeSchema(BaseModel):
    action: Literal["add", "update", "move", "delete"]
    node_type_id: int
    node_id: int | None = None
    hierarchy_set_id: int | None = None
    parent_node_id: int | None = None
    properties: dict[str, str] = {}


class ValidationResult(BaseModel):
    valid: bool
    errors: list[str]
