"""Tokenizer and settings."""

import pytest

from ytmcp.config import load_settings
from ytmcp.text import tokenize


def test_tokenize_lowercases_and_drops_stopwords():
    assert tokenize("The Python Lists & List Comprehensions Explained!") == [
        "python", "lists", "list", "comprehensions", "explained"]
    assert tokenize("") == []
    assert tokenize(None) == []


def test_default_settings_are_offline_and_read_only():
    settings = load_settings({})
    assert settings.provider == "fixture"
    assert settings.enable_writes is False
    assert settings.daily_quota == 10_000


def test_settings_from_env():
    settings = load_settings({"YTMCP_PROVIDER": "live", "YTMCP_ENABLE_WRITES": "1",
                              "YTMCP_DAILY_QUOTA": "300"})
    assert (settings.provider, settings.enable_writes, settings.daily_quota) == ("live", True, 300)


def test_bad_provider_rejected():
    with pytest.raises(ValueError):
        load_settings({"YTMCP_PROVIDER": "scraper"})
