import uuid
from datetime import datetime

from sqlalchemy import DateTime, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class Connector(Base):
    """One registered Nango connection, scoped to a module."""

    __tablename__ = "connectors"
    __table_args__ = (UniqueConstraint("integration", "connection_id", name="uq_connectors_integration_connection"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    module_id: Mapped[str] = mapped_column(String(32), index=True)
    integration: Mapped[str] = mapped_column(String(64))
    connection_id: Mapped[str] = mapped_column(String(128))
    name: Mapped[str] = mapped_column(String(120))
    status: Mapped[str] = mapped_column(String(32), default="Connected")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
