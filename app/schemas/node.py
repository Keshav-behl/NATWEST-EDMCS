from datetime import datetime

from pydantic import BaseModel


class NodeCreate(BaseModel):
    node_type_id: int
    properties: dict[str, str] = {}
    active: bool = True


class NodeUpdate(BaseModel):
    properties: dict[str, str] = {}
    active: bool | None = None


class NodeRead(BaseModel):
    id: int
    node_type_id: int
    active: bool
    created_at: datetime
    properties: dict[str, str]
