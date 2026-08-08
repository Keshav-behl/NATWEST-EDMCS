from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.application import Application
from app.models.role import Role, UserRole
from app.schemas.role import RoleCreate, RoleRead, UserRoleCreate, UserRoleRead

router = APIRouter(tags=["roles"])


def _get_or_create_role(db: Session, name: str) -> Role:
    role = db.query(Role).filter(Role.name == name).first()
    if role is None:
        role = Role(name=name)
        db.add(role)
        db.flush()
    return role


@router.post("/roles", response_model=RoleRead, status_code=201)
def create_role(payload: RoleCreate, db: Session = Depends(get_db)):
    role = _get_or_create_role(db, payload.name)
    db.commit()
    db.refresh(role)
    return role


@router.get("/roles", response_model=list[RoleRead])
def list_roles(db: Session = Depends(get_db)):
    return db.query(Role).order_by(Role.id).all()


@router.post("/user-roles", response_model=UserRoleRead, status_code=201)
def create_user_role(payload: UserRoleCreate, db: Session = Depends(get_db)):
    if payload.scope_application_id is not None and db.get(
        Application, payload.scope_application_id
    ) is None:
        raise HTTPException(status_code=404, detail="Application not found")

    role = _get_or_create_role(db, payload.role_name)
    user_role = UserRole(
        user_id=payload.user_id,
        role_id=role.id,
        scope_application_id=payload.scope_application_id,
    )
    db.add(user_role)
    db.commit()
    db.refresh(user_role)
    return user_role


@router.get("/user-roles", response_model=list[UserRoleRead])
def list_user_roles(db: Session = Depends(get_db)):
    return db.query(UserRole).order_by(UserRole.id).all()
