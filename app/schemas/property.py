from pydantic import BaseModel, ConfigDict


class PropertyCreate(BaseModel):
    node_type_id: int
    name: str
    data_type: str
    required: bool = False
    unique_in_dimension: bool = False
    regex: str | None = None
    allowed_values: list[str] | None = None
    leaf_only: bool = False


class PropertyRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    node_type_id: int
    name: str
    data_type: str
    required: bool
    unique_in_dimension: bool
    regex: str | None
    allowed_values: list[str] | None
    leaf_only: bool
