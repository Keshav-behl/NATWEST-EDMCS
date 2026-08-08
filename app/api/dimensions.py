from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.application import Application
from app.models.dimension import Dimension
from app.schemas.dimension import DimensionCreate, DimensionRead

router = APIRouter(prefix="/dimensions", tags=["dimensions"])


@router.post("", response_model=DimensionRead, status_code=201)
def create_dimension(payload: DimensionCreate, db: Session = Depends(get_db)):
    application = db.get(Application, payload.application_id)
    if application is None:
        raise HTTPException(status_code=404, detail="Application not found")

    dimension = Dimension(
        application_id=payload.application_id,
        name=payload.name,
        description=payload.description,
    )
    db.add(dimension)
    db.commit()
    db.refresh(dimension)
    return dimension


@router.get("", response_model=list[DimensionRead])
def list_dimensions(db: Session = Depends(get_db)):
    return db.query(Dimension).order_by(Dimension.id).all()
