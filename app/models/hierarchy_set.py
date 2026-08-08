from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class HierarchySet(Base):
    __tablename__ = "hierarchy_sets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    dimension_id: Mapped[int] = mapped_column(
        ForeignKey("dimensions.id"), nullable=False
    )
    name: Mapped[str] = mapped_column(String, nullable=False)
    parent_node_type_id: Mapped[int] = mapped_column(
        ForeignKey("node_types.id"), nullable=False
    )
    child_node_type_id: Mapped[int] = mapped_column(
        ForeignKey("node_types.id"), nullable=False
    )
    max_depth: Mapped[int | None] = mapped_column(Integer, nullable=True)

    edges: Mapped[list["HierarchyEdge"]] = relationship(
        "HierarchyEdge", back_populates="hierarchy_set", cascade="all, delete-orphan"
    )
