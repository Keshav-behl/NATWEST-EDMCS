from pydantic import BaseModel, ConfigDict


class NodeSetCreate(BaseModel):
    hierarchy_set_id: int
    root_node_id: int | None = None
    include_subtree: bool = True


class NodeSetRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    hierarchy_set_id: int
    root_node_id: int | None
    include_subtree: bool


class ViewpointCreate(BaseModel):
    node_type_id: int
    hierarchy_set_id: int
    node_set_id: int
    name: str


class ViewpointRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    node_type_id: int
    hierarchy_set_id: int
    node_set_id: int
    name: str


class TreeNode(BaseModel):
    id: int
    properties: dict[str, str]
    children: list["TreeNode"]


class ViewpointTree(BaseModel):
    viewpoint_id: int
    roots: list[TreeNode]


TreeNode.model_rebuild()
