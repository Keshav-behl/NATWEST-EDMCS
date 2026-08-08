from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


class RoleCreate(BaseModel):
    name: Literal["viewer", "steward", "approver", "admin"]


class RoleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class UserRoleCreate(BaseModel):
    user_id: str
    role_name: Literal["viewer", "steward", "approver", "admin"]
    scope_application_id: int | None = None


class UserRoleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: str
    role_id: int
    scope_application_id: int | None


class ApprovalPolicyCreate(BaseModel):
    node_type_id: int
    stages: int


class ApprovalPolicyRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    node_type_id: int
    stages: int


class ApprovalRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    request_id: int
    stage: int
    approver_user_id: str | None
    decision: str
    decided_at: datetime | None
