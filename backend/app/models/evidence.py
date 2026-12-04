import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class Evidence(Base):
    """A file or record that proves a control. Kept even if its connector is removed."""

    __tablename__ = "evidences"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    module_id: Mapped[str] = mapped_column(String(32), index=True)
    project_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("projects.id", ondelete="RESTRICT"), index=True)
    control_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        ForeignKey("compliance_controls.id", ondelete="SET NULL"), nullable=True, index=True,
    )
    connector_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("connectors.id", ondelete="SET NULL"), nullable=True)
    title: Mapped[str] = mapped_column(String(200))
    evidence_type: Mapped[str] = mapped_column(String(32))
    source_ref: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    storage_key: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    collected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
