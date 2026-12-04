import uuid
from datetime import datetime

from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

MODULE_ID = r"^[a-z0-9-]+$"
INTEGRATION = r"^[a-z0-9_-]+$"


class ConnectSessionRequest(BaseModel):
    module_id: str = Field(..., min_length=1, max_length=32, pattern=MODULE_ID)
    integration: str = Field(..., min_length=1, max_length=64, pattern=INTEGRATION)


class ConnectSessionResponse(BaseModel):
    token: str


class ConnectorCreate(BaseModel):
    module_id: str = Field(..., min_length=1, max_length=32, pattern=MODULE_ID)
    integration: str = Field(..., min_length=1, max_length=64, pattern=INTEGRATION)
    connection_id: str = Field(..., min_length=1, max_length=128)
    name: str = Field(..., min_length=1, max_length=120)


class ConnectorOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    module_id: str
    integration: str
    connection_id: str
    name: str
    status: str
    created_at: datetime
    system_label: Optional[str] = None
    logo_url: Optional[str] = None


class CatalogItem(BaseModel):
    key: str
    label: str
    categories: list[str]
    auth_mode: str
    logo_url: Optional[str] = None
    integration_key: Optional[str] = None

    @property
    def ready(self) -> bool:
        return self.integration_key is not None


class CatalogPage(BaseModel):
    items: list[CatalogItem]
    total: int
    categories: list[str]
