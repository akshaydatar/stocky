import pytest
from src.config import Settings


def test_get_allowed_origins_always_includes_localhost():
    origins = Settings.get_allowed_origins()
    assert "http://localhost:3000" in origins


def test_get_allowed_origins_dedupes_and_strips(monkeypatch):
    monkeypatch.setattr(
        Settings, "ALLOWED_ORIGINS", " https://app.example.com , http://localhost:3000 ,,"
    )
    origins = Settings.get_allowed_origins()
    assert origins == ["https://app.example.com", "http://localhost:3000"]


def test_get_tavily_key_prefers_env_value(monkeypatch):
    monkeypatch.setattr(Settings, "_TAVILY_API_KEY", "env-key")
    assert Settings.get_tavily_key() == "env-key"


def test_get_tavily_key_falls_back_to_vault_and_raises(monkeypatch):
    monkeypatch.setattr(Settings, "_TAVILY_API_KEY", None)
    with pytest.raises(NotImplementedError, match="TAVILY_API_KEY"):
        Settings.get_tavily_key()


def test_get_alpaca_key_falls_back_to_vault_and_raises(monkeypatch):
    monkeypatch.setattr(Settings, "_ALPACA_API_KEY", None)
    with pytest.raises(NotImplementedError, match="ALPACA_API_KEY"):
        Settings.get_alpaca_key()


def test_get_alpaca_secret_falls_back_to_vault_and_raises(monkeypatch):
    monkeypatch.setattr(Settings, "_ALPACA_SECRET_KEY", None)
    with pytest.raises(NotImplementedError, match="ALPACA_SECRET_KEY"):
        Settings.get_alpaca_secret()


def test_get_google_key_falls_back_to_vault_and_raises(monkeypatch):
    monkeypatch.setattr(Settings, "_GOOGLE_API_KEY", None)
    with pytest.raises(NotImplementedError, match="GOOGLE_API_KEY"):
        Settings.get_google_key()


def test_get_supabase_client_raises_without_credentials(monkeypatch):
    monkeypatch.setattr(Settings, "SUPABASE_URL", None)
    Settings._get_supabase_client.cache_clear()
    try:
        with pytest.raises(ValueError, match="Supabase environment variables"):
            Settings._get_supabase_client()
    finally:
        # lru_cache never caches a raised exception, but clear defensively
        # so this test can't leak a stale entry into other tests.
        Settings._get_supabase_client.cache_clear()


def test_get_supabase_client_builds_client_with_credentials():
    Settings._get_supabase_client.cache_clear()
    try:
        client = Settings._get_supabase_client()
        assert client is not None
        # lru_cache(maxsize=1) keyed only on cls -> same instance on repeat calls
        assert Settings._get_supabase_client() is client
    finally:
        Settings._get_supabase_client.cache_clear()
