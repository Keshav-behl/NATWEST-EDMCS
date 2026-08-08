from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class NodeType(Base):
    __tablename__ = "node_types"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    dimension_id: Mapped[int] = mapped_column(
        ForeignKey("dimensions.id"), nullable=False
    )
    name: Mapped[str] = mapped_column(String, nullable=False)

    properties: Mapped[list["Property"]] = relationship(
        "Property", back_populates="node_type", cascade="all, delete-orphan"
    )
