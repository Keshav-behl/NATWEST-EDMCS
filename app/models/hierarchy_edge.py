from sqlalchemy import ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class HierarchyEdge(Base):
    __tablename__ = "hierarchy_edges"
    __table_args__ = (
        UniqueConstraint(
            "hierarchy_set_id", "child_node_id", name="uq_one_parent_per_child"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    hierarchy_set_id: Mapped[int] = mapped_column(
        ForeignKey("hierarchy_sets.id"), nullable=False
    )
    parent_node_id: Mapped[int] = mapped_column(ForeignKey("nodes.id"), nullable=False)
    child_node_id: Mapped[int] = mapped_column(ForeignKey("nodes.id"), nullable=False)

    hierarchy_set: Mapped["HierarchySet"] = relationship(
        "HierarchySet", back_populates="edges"
    )
