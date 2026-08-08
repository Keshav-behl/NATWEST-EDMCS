from pydantic import BaseModel, ConfigDict


class HierarchySetCreate(BaseModel):
    dimension_id: int
    name: str
    parent_node_type_id: int
    child_node_type_id: int
    max_depth: int | None = None


class HierarchySetRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    dimension_id: int
    name: str
    parent_node_type_id: int
    child_node_type_id: int
    max_depth: int | None


class HierarchyEdgeCreate(BaseModel):
    parent_node_id: int
    child_node_id: int


class HierarchyEdgeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    hierarchy_set_id: int
    parent_node_id: int
    child_node_id: int
