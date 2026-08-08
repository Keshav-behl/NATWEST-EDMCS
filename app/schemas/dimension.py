from pydantic import BaseModel, ConfigDict


class DimensionCreate(BaseModel):
    application_id: int
    name: str
    description: str | None = None


class DimensionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    application_id: int
    name: str
    description: str | None
