from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.node import Node
from app.models.node_property_value import NodePropertyValue
from app.models.node_type import NodeType
from app.schemas.node import NodeCreate, NodeRead, NodeUpdate
from app.services.node_validation import NodeValidationError, validate_property_values

router = APIRouter(prefix="/nodes", tags=["nodes"])


def _to_read(node: Node) -> NodeRead:
    properties = {
        pv.property.name: pv.value for pv in node.property_values if pv.value is not None
    }
    return NodeRead(
        id=node.id,
        node_type_id=node.node_type_id,
        active=node.active,
        created_at=node.created_at,
        properties=properties,
    )


@router.post("", response_model=NodeRead, status_code=201)
def create_node(payload: NodeCreate, db: Session = Depends(get_db)):
    node_type = db.get(NodeType, payload.node_type_id)
    if node_type is None:
        raise HTTPException(status_code=404, detail="Node type not found")

    try:
        validate_property_values(db, node_type, payload.properties)
    except NodeValidationError as exc:
        raise HTTPException(status_code=422, detail=exc.errors)

    node = Node(node_type_id=payload.node_type_id, active=payload.active)
    db.add(node)
    db.flush()

    properties_by_name = {p.name: p for p in node_type.properties}
    for name, value in payload.properties.items():
        db.add(
            NodePropertyValue(
                node_id=node.id,
                property_id=properties_by_name[name].id,
                value=value,
            )
        )

    db.commit()
    db.refresh(node)
    return _to_read(node)


@router.get("", response_model=list[NodeRead])
def list_nodes(db: Session = Depends(get_db)):
    nodes = db.query(Node).order_by(Node.id).all()
    return [_to_read(n) for n in nodes]


@router.get("/{node_id}", response_model=NodeRead)
def get_node(node_id: int, db: Session = Depends(get_db)):
    node = db.get(Node, node_id)
    if node is None:
        raise HTTPException(status_code=404, detail="Node not found")
    return _to_read(node)


@router.patch("/{node_id}", response_model=NodeRead)
def update_node(node_id: int, payload: NodeUpdate, db: Session = Depends(get_db)):
    node = db.get(Node, node_id)
    if node is None:
        raise HTTPException(status_code=404, detail="Node not found")

    node_type = node.node_type
    existing = {pv.property.name: pv.value for pv in node.property_values}
    merged = {**existing, **payload.properties}

    try:
        validate_property_values(db, node_type, merged, exclude_node_id=node.id)
    except NodeValidationError as exc:
        raise HTTPException(status_code=422, detail=exc.errors)

    properties_by_name = {p.name: p for p in node_type.properties}
    existing_values_by_property_id = {pv.property_id: pv for pv in node.property_values}

    for name, value in payload.properties.items():
        prop = properties_by_name[name]
        existing_value = existing_values_by_property_id.get(prop.id)
        if existing_value is not None:
            existing_value.value = value
        else:
            db.add(NodePropertyValue(node_id=node.id, property_id=prop.id, value=value))

    if payload.active is not None:
        node.active = payload.active

    db.commit()
    db.refresh(node)
    return _to_read(node)
