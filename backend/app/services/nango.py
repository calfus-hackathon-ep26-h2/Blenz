"""Client for the Nango API. The only place that talks to Nango."""
from typing import Any
from urllib.parse import quote

import httpx


class NangoError(Exception):
    """A failure that should be returned to the caller as an HTTP error."""

    def __init__(self, status_code: int, detail: str) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


class NangoClient:
    def __init__(self, http: httpx.AsyncClient, base_url: str, secret_key: str) -> None:
        self._http = http
        self._base_url = base_url
        self._secret_key = secret_key

    async def get_connection(self, integration: str, connection_id: str, force_refresh: bool = False) -> dict[str, Any]:
        """Return Nango's connection record, including `credentials`.

        `integration` is the Nango provider_config_key (e.g. github, jira, confluence, aws).
        """
        if not self._secret_key:
            raise NangoError(503, "NANGO_SECRET_KEY is not configured on the backend")

        params = {"provider_config_key": integration}
        if force_refresh:
            params["force_refresh"] = "true"

        try:
            resp = await self._http.get(
                f"{self._base_url}/connection/{quote(connection_id, safe='')}",
                params=params,
                headers={"Authorization": f"Bearer {self._secret_key}"},
            )
        except httpx.HTTPError as exc:
            raise NangoError(502, f"Could not reach Nango: {exc.__class__.__name__}")

        if resp.status_code == 404:
            raise NangoError(404, f"No connection '{connection_id}' for integration '{integration}'")
        if resp.status_code in (401, 403):
            raise NangoError(502, "Nango rejected the backend's secret key")
        if resp.status_code >= 400:
            raise NangoError(502, f"Nango error {resp.status_code}")
        return resp.json()
