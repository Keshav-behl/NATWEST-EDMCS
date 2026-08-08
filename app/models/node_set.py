from sqlalchemy import Boolean, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class NodeSet(Base):
    __tablename__ = "node_sets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    hierarchy_set_id: Mapped[int] = mapped_column(
        ForeignKey("hierarchy_sets.id"), nullable=False
    )
    root_node_id: Mapped[int | None] = mapped_column(
        ForeignKey("nodes.id"), nullable=True
    )
    include_subtree: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
