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
        params: dict[str, str] = {"provider_config_key": integration}
        if force_refresh:
            params["force_refresh"] = "true"
        resp = await self._send("GET", _connection_path(connection_id), params=params)
        self._raise_for_status(resp, f"No connection '{connection_id}' for integration '{integration}'")
        return resp.json()

    async def delete_connection(self, integration: str, connection_id: str) -> None:
        resp = await self._send("DELETE", _connection_path(connection_id), params={"provider_config_key": integration})
        if resp.status_code == 404 or _is_unknown_connection(resp):
            return
        self._raise_for_status(resp, "")

    async def create_connect_session(self, end_user_id: str, integration: str) -> str:
        """Return a token the browser uses to open Nango's Connect UI for one integration."""
        body = {"end_user": {"id": end_user_id}, "allowed_integrations": [integration]}
        resp = await self._send("POST", "/connect/sessions", json=body)
        self._raise_for_status(resp, "Nango did not create a connect session")
        return resp.json()["data"]["token"]

    async def list_providers(self) -> list[dict[str, Any]]:
        resp = await self._send("GET", "/providers")
        self._raise_for_status(resp, "")
        return resp.json()["data"]

    async def list_integrations(self) -> list[dict[str, Any]]:
        resp = await self._send("GET", "/integrations")
        self._raise_for_status(resp, "")
        return resp.json()["data"]

    async def _send(self, method: str, path: str, **kwargs: Any) -> httpx.Response:
        if not self._secret_key:
            raise NangoError(503, "NANGO_SECRET_KEY is not configured on the backend")
        try:
            return await self._http.request(
                method,
                f"{self._base_url}{path}",
                headers={"Authorization": f"Bearer {self._secret_key}"},
                **kwargs,
            )
        except httpx.HTTPError as exc:
            raise NangoError(502, f"Could not reach Nango: {exc.__class__.__name__}")

    @staticmethod
    def _raise_for_status(resp: httpx.Response, not_found_detail: str) -> None:
        if resp.status_code == 404:
            raise NangoError(404, not_found_detail)
        if resp.status_code in (401, 403):
            raise NangoError(502, "Nango rejected the backend's secret key")
        if resp.status_code >= 400:
            raise NangoError(502, f"Nango error {resp.status_code}")


def _connection_path(connection_id: str) -> str:
    return f"/connection/{quote(connection_id, safe='')}"


def _is_unknown_connection(resp: httpx.Response) -> bool:
    try:
        return resp.json()["error"]["code"] == "unknown_connection"
    except (ValueError, KeyError, TypeError):
        return False
