from datetime import datetime

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.extract import FullExtract, IncrementalExtract
from app.services.extract import full_extract, incremental_extract

router = APIRouter(prefix="/extracts", tags=["extracts"])


@router.get("/full", response_model=FullExtract)
def get_full_extract(db: Session = Depends(get_db)):
    return full_extract(db)


@router.get("/incremental", response_model=IncrementalExtract)
def get_incremental_extract(since: datetime, db: Session = Depends(get_db)):
    return incremental_extract(db, since)
