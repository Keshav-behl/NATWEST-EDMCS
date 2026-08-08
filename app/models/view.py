from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class View(Base):
    __tablename__ = "views"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String, nullable=False)


class ViewViewpoint(Base):
    __tablename__ = "view_viewpoints"

    view_id: Mapped[int] = mapped_column(ForeignKey("views.id"), primary_key=True)
    viewpoint_id: Mapped[int] = mapped_column(
        ForeignKey("viewpoints.id"), primary_key=True
    )
