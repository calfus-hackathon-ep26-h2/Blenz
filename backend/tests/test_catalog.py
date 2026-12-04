import httpx

from app.schemas.connectors import CatalogItem
from app.services.catalog import build_items, filter_items, integration_labels
from tests.conftest import API_KEY

PROVIDERS = [
    {"name": "github-pat", "display_name": "GitHub (PAT)", "categories": ["dev-tools"], "auth_mode": "API_KEY", "logo_url": "https://x/gh.svg"},
    {"name": "jira", "display_name": "Jira", "categories": ["ticketing", "productivity"], "auth_mode": "OAUTH2", "logo_url": None},
    {"name": "slack", "display_name": "Slack", "categories": ["communication"], "auth_mode": "OAUTH2", "logo_url": None},
]
INTEGRATIONS = [{"unique_key": "github", "provider": "github-pat", "display_name": "github"}]


def test_ready_providers_sort_first_and_carry_the_integration_key():
    items = build_items(PROVIDERS, INTEGRATIONS)
    assert [i.key for i in items] == ["github-pat", "jira", "slack"]
    assert items[0].ready and items[0].integration_key == "github"
    assert not items[1].ready and items[1].integration_key is None


def test_filter_by_text_and_category_with_paging():
    items = build_items(PROVIDERS, INTEGRATIONS)
    page, total = filter_items(items, "JI", "", 0, 10)
    assert [i.key for i in page] == ["jira"] and total == 1
    page, total = filter_items(items, "", "ticketing", 0, 10)
    assert total == 1
    page, total = filter_items(items, "", "", 1, 1)
    assert total == 3 and [i.key for i in page] == ["jira"]


def test_integration_labels_map_connectors_to_names_and_logos():
    labels = integration_labels(PROVIDERS, INTEGRATIONS)
    assert labels["github"] == {"system_label": "GitHub (PAT)", "logo_url": "https://x/gh.svg"}


def test_catalog_route_lists_providers_from_nango(make_client, auth_headers):
    def nango(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/providers":
            return httpx.Response(200, json={"data": PROVIDERS})
        if request.url.path == "/integrations":
            return httpx.Response(200, json={"data": INTEGRATIONS})
        return httpx.Response(404, json={})

    with make_client(nango) as client:
        r = client.get("/connectors/catalog", params={"q": "git"}, headers=auth_headers)
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 1
    assert body["items"][0]["integration_key"] == "github"
    assert "dev-tools" in body["categories"]


def test_ready_only_hides_platforms_without_an_integration():
    items = build_items(PROVIDERS, INTEGRATIONS)
    page, total = filter_items(items, "", "", 0, 10, ready_only=True)
    assert [i.key for i in page] == ["github-pat"] and total == 1
