"""The agent form can override .env settings for one run."""

import pytest

from src.tools.tools import CredentialError, _setting


def test_form_value_wins_over_env(monkeypatch):
    monkeypatch.setenv("LEGISGENIE_API_URL", "http://from-env:8000")
    assert _setting("https://from-form.ngrok-free.dev/", "LEGISGENIE_API_URL") == (
        "https://from-form.ngrok-free.dev"
    )


def test_env_then_default(monkeypatch):
    monkeypatch.delenv("NANGO_INTEGRATION", raising=False)
    assert _setting(None, "NANGO_INTEGRATION", "confluence-basic") == "confluence-basic"
    monkeypatch.setenv("NANGO_INTEGRATION", "confluence")
    assert _setting("", "NANGO_INTEGRATION", "confluence-basic") == "confluence"


def test_missing_required_setting_is_an_error(monkeypatch):
    monkeypatch.delenv("NANGO_CONNECTION_ID", raising=False)
    with pytest.raises(CredentialError):
        _setting(None, "NANGO_CONNECTION_ID")
