from datetime import datetime

from pydantic import BaseModel


class NodeExtractItem(BaseModel):
    id: int
    node_type_id: int
    active: bool
    properties: dict[str, str]


class EdgeExtractItem(BaseModel):
    id: int
    hierarchy_set_id: int
    parent_node_id: int
    child_node_id: int


class FullExtract(BaseModel):
    nodes: list[NodeExtractItem]
    edges: list[EdgeExtractItem]


class IncrementalExtract(BaseModel):
    since: datetime
    nodes: list[NodeExtractItem]
    edges: list[EdgeExtractItem]
    deleted_node_ids: list[int]
