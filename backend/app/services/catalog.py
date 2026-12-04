"""Nango's provider catalog: every platform Nango supports, and which ones have an integration set up."""
import asyncio
import time
from typing import Any, Optional

from app.schemas.connectors import CatalogItem
from app.services.nango import NangoClient

CACHE_SECONDS = 300


def build_items(providers: list[dict[str, Any]], integrations: list[dict[str, Any]]) -> list[CatalogItem]:
    integration_keys: dict[str, str] = {}
    for integration in integrations:
        integration_keys.setdefault(integration["provider"], integration["unique_key"])
    items = [
        CatalogItem(
            key=p["name"],
            label=p.get("display_name") or p["name"],
            categories=p.get("categories") or [],
            auth_mode=p.get("auth_mode") or "",
            logo_url=p.get("logo_url"),
            integration_key=integration_keys.get(p["name"]),
        )
        for p in providers
    ]
    return sorted(items, key=lambda item: (not item.ready, item.label.lower()))


def filter_items(
    items: list[CatalogItem], q: str, category: str, offset: int, limit: int, ready_only: bool = False,
) -> tuple[list[CatalogItem], int]:
    needle = q.strip().lower()
    matched = [
        item for item in items
        if (item.ready or not ready_only)
        and (not category or category in item.categories)
        and (not needle or needle in item.label.lower() or needle in item.key)
    ]
    return matched[offset:offset + limit], len(matched)


def integration_labels(providers: list[dict[str, Any]], integrations: list[dict[str, Any]]) -> dict[str, dict[str, Optional[str]]]:
    by_name = {p["name"]: p for p in providers}
    labels: dict[str, dict[str, Optional[str]]] = {}
    for integration in integrations:
        provider = by_name.get(integration["provider"], {})
        labels[integration["unique_key"]] = {
            "system_label": provider.get("display_name") or integration.get("display_name") or integration["unique_key"],
            "logo_url": provider.get("logo_url"),
        }
    return labels


class CatalogCache:
    """Holds Nango's provider and integration lists for a few minutes, so browsing does not call Nango each time."""

    def __init__(self) -> None:
        self._loaded_at = 0.0
        self._providers: list[dict[str, Any]] = []
        self._integrations: list[dict[str, Any]] = []
        self._lock = asyncio.Lock()

    async def get(self, nango: NangoClient) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        if time.monotonic() - self._loaded_at >= CACHE_SECONDS:
            async with self._lock:
                if time.monotonic() - self._loaded_at >= CACHE_SECONDS:
                    providers = await nango.list_providers()
                    integrations = await nango.list_integrations()
                    self._providers, self._integrations = providers, integrations
                    self._loaded_at = time.monotonic()
        return self._providers, self._integrations
