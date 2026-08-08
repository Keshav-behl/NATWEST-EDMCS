from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


class RequestCreate(BaseModel):
    viewpoint_id: int
    created_by: str


class RequestRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    viewpoint_id: int
    status: str
    created_by: str
    created_at: datetime


class RequestItemCreate(BaseModel):
    action: Literal["add", "move", "update", "delete"]
    node_id: int | None = None
    field: str | None = None
    old_value: str | None = None
    new_value: str | None = None


class RequestItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    request_id: int
    action: str
    node_id: int | None
    field: str | None
    old_value: str | None
    new_value: str | None


class ApprovalDecisionRequest(BaseModel):
    user_id: str
