from sqlalchemy import JSON, Boolean, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Property(Base):
    __tablename__ = "properties"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    node_type_id: Mapped[int] = mapped_column(
        ForeignKey("node_types.id"), nullable=False
    )
    name: Mapped[str] = mapped_column(String, nullable=False)
    data_type: Mapped[str] = mapped_column(String, nullable=False)
    required: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    unique_in_dimension: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
    regex: Mapped[str | None] = mapped_column(String, nullable=True)
    allowed_values: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    leaf_only: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    node_type: Mapped["NodeType"] = relationship(
        "NodeType", back_populates="properties"
    )
