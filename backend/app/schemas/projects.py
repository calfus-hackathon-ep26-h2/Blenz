import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.schemas.connectors import MODULE_ID


class ConnectorRef(BaseModel):
    id: uuid.UUID
    name: str
    integration: str


class ProjectCreate(BaseModel):
    module_id: str = Field(..., min_length=1, max_length=32, pattern=MODULE_ID)
    name: str = Field(..., min_length=1, max_length=120)
    description: Optional[str] = Field(None, max_length=2000)
    connector_ids: list[uuid.UUID] = Field(default_factory=list, max_length=50)


class ProjectOut(BaseModel):
    id: uuid.UUID
    module_id: str
    name: str
    description: Optional[str]
    status: str
    owner_name: Optional[str]
    created_at: datetime
    connectors: list[ConnectorRef]
