from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class ApprovalPolicy(Base):
    __tablename__ = "approval_policies"
    __table_args__ = (UniqueConstraint("node_type_id", name="uq_policy_per_node_type"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    node_type_id: Mapped[int] = mapped_column(
        ForeignKey("node_types.id"), nullable=False
    )
    stages: Mapped[int] = mapped_column(Integer, nullable=False)


class Approval(Base):
    __tablename__ = "approvals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    request_id: Mapped[int] = mapped_column(ForeignKey("requests.id"), nullable=False)
    stage: Mapped[int] = mapped_column(Integer, nullable=False)
    approver_user_id: Mapped[str | None] = mapped_column(String, nullable=True)
    decision: Mapped[str] = mapped_column(String, default="pending", nullable=False)
    decided_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
