from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Node(Base):
    __tablename__ = "nodes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    node_type_id: Mapped[int] = mapped_column(
        ForeignKey("node_types.id"), nullable=False
    )
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    node_type: Mapped["NodeType"] = relationship("NodeType")
    property_values: Mapped[list["NodePropertyValue"]] = relationship(
        "NodePropertyValue", back_populates="node", cascade="all, delete-orphan"
    )
