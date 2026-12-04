from typing import Any, Optional

from pydantic import BaseModel


class CredentialResponse(BaseModel):
    integration: str
    connection_id: str
    type: Optional[str] = None
    # Set for OAuth and API-key connections
    token: Optional[str] = None
    token_type: Optional[str] = None
    expires_at: Optional[str] = None
    # Set for other credential types (Basic auth, AWS, custom fields)
    credentials: Optional[dict[str, Any]] = None
