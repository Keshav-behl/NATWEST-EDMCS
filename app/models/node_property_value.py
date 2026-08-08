from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class NodePropertyValue(Base):
    __tablename__ = "node_property_values"

    node_id: Mapped[int] = mapped_column(
        ForeignKey("nodes.id"), primary_key=True
    )
    property_id: Mapped[int] = mapped_column(
        ForeignKey("properties.id"), primary_key=True
    )
    value: Mapped[str | None] = mapped_column(String, nullable=True)

    node: Mapped["Node"] = relationship("Node", back_populates="property_values")
    property: Mapped["Property"] = relationship("Property")
