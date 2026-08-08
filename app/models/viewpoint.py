from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Viewpoint(Base):
    __tablename__ = "viewpoints"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    node_type_id: Mapped[int] = mapped_column(
        ForeignKey("node_types.id"), nullable=False
    )
    hierarchy_set_id: Mapped[int] = mapped_column(
        ForeignKey("hierarchy_sets.id"), nullable=False
    )
    node_set_id: Mapped[int] = mapped_column(
        ForeignKey("node_sets.id"), nullable=False
    )
    name: Mapped[str] = mapped_column(String, nullable=False)
