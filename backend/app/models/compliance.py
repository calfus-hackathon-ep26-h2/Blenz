import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class CompliancePolicy(Base):
    """A framework or internal policy, such as ISO 27001 or an IT access policy."""

    __tablename__ = "compliance_policies"
    __table_args__ = (UniqueConstraint("module_id", "code", name="uq_compliance_policies_module_code"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    module_id: Mapped[str] = mapped_column(String(32), index=True)
    code: Mapped[str] = mapped_column(String(64))
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    version: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="Active")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    controls: Mapped[list["ComplianceControl"]] = relationship(
        back_populates="policy", cascade="all, delete-orphan", order_by="ComplianceControl.code",
    )


class ComplianceControl(Base):
    """One criterion inside a policy, such as 'A.9.4.2 Secure log-on'. Evidence is collected against it."""

    __tablename__ = "compliance_controls"
    __table_args__ = (UniqueConstraint("policy_id", "code", name="uq_compliance_controls_policy_code"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    policy_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("compliance_policies.id", ondelete="CASCADE"), index=True)
    code: Mapped[str] = mapped_column(String(64))
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    severity: Mapped[str] = mapped_column(String(16), default="Medium")
    check_type: Mapped[str] = mapped_column(String(16), default="manual")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    policy: Mapped["CompliancePolicy"] = relationship(back_populates="controls")
