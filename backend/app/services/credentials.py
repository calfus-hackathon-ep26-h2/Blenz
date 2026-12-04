"""Turns Nango's per-provider credentials into one response shape. Pure functions, no I/O."""
from typing import Any

# Never returned to callers.
_SECRET_FIELDS_NEVER_RETURNED = ("refresh_token",)


def normalize_credentials(credentials: dict[str, Any]) -> dict[str, Any]:
    """OAuth (access_token) and API-key (apiKey) connections -> `token`.
    Any other credential type -> its fields under `credentials`."""
    cred_type = credentials.get("type")
    token = credentials.get("access_token") or credentials.get("apiKey")
    if token:
        return {
            "type": cred_type,
            "token": token,
            "token_type": "Bearer",
            "expires_at": credentials.get("expires_at"),
        }
    fields = {
        k: v for k, v in credentials.items()
        if k != "type" and k not in _SECRET_FIELDS_NEVER_RETURNED
    }
    return {"type": cred_type, "credentials": fields}
