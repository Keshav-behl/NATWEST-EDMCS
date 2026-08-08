from pydantic import BaseModel, ConfigDict


class NodeTypeCreate(BaseModel):
    dimension_id: int
    name: str


class NodeTypeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    dimension_id: int
    name: str
