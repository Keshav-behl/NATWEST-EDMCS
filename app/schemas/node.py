from datetime import datetime

from pydantic import BaseModel


class NodeCreate(BaseModel):
    node_type_id: int
    properties: dict[str, str] = {}


class NodeUpdate(BaseModel):
    properties: dict[str, str] = {}


class NodeRead(BaseModel):
    id: int
    node_type_id: int
    created_at: datetime
    properties: dict[str, str]
