from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models.dimension import Dimension
from app.models.node_type import NodeType
from app.models.request import Request
from app.models.role import Role, UserRole
from app.models.viewpoint import Viewpoint


def get_request_application_id(db: Session, request: Request) -> int:
    viewpoint = db.get(Viewpoint, request.viewpoint_id)
    node_type = db.get(NodeType, viewpoint.node_type_id)
    dimension = db.get(Dimension, node_type.dimension_id)
    return dimension.application_id


def user_has_role(
    db: Session, user_id: str, role_name: str, application_id: int
) -> bool:
    query = (
        db.query(UserRole)
        .join(Role, UserRole.role_id == Role.id)
        .filter(
            UserRole.user_id == user_id,
            Role.name == role_name,
            or_(
                UserRole.scope_application_id == application_id,
                UserRole.scope_application_id.is_(None),
            ),
        )
    )
    return query.first() is not None
