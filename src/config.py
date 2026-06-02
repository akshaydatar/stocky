import os
from functools import lru_cache
from typing import Optional
from dotenv import load_dotenv
from supabase import create_client, Client

load_dotenv()

class Settings:
    # Common variables
    SUPABASE_URL = os.getenv("SUPABASE_URL")
    # For backend, use the service role key to bypass RLS when acting as the system,
    # or the anon key when mocking client operations.
    SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY")
    DATABASE_URL = os.getenv("DATABASE_URL")

    # JWT secret for verifying Supabase-issued JWTs (HS256)
    SUPABASE_JWT_SECRET = os.getenv("SUPABASE_JWT_SECRET")

    # CORS allowed origins (comma-separated); localhost:3000 is always included
    ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000")

    # API Keys: Local ENV first, Vault fallback
    _TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
    _ALPACA_API_KEY = os.getenv("ALPACA_API_KEY")
    _ALPACA_SECRET_KEY = os.getenv("ALPACA_SECRET_KEY")
    _GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")

    @classmethod
    @lru_cache(maxsize=1)
    def _get_supabase_client(cls) -> Client:
        if not cls.SUPABASE_URL or not cls.SUPABASE_SERVICE_ROLE_KEY:
            raise ValueError("Supabase environment variables are missing.")
        return create_client(cls.SUPABASE_URL, cls.SUPABASE_SERVICE_ROLE_KEY)

    @classmethod
    def get_allowed_origins(cls) -> list:
        """Return a deduplicated list of allowed CORS origins."""
        origins = [o.strip() for o in cls.ALLOWED_ORIGINS.split(",") if o.strip()]
        if "http://localhost:3000" not in origins:
            origins.append("http://localhost:3000")
        return origins

    @classmethod
    def get_tavily_key(cls) -> str:
        return cls._TAVILY_API_KEY or cls._fetch_from_vault("TAVILY_API_KEY")

    @classmethod
    def get_alpaca_key(cls) -> str:
        return cls._ALPACA_API_KEY or cls._fetch_from_vault("ALPACA_API_KEY")

    @classmethod
    def get_alpaca_secret(cls) -> str:
        return cls._ALPACA_SECRET_KEY or cls._fetch_from_vault("ALPACA_SECRET_KEY")

    @classmethod
    def get_google_key(cls) -> str:
        return cls._GOOGLE_API_KEY or cls._fetch_from_vault("GOOGLE_API_KEY")

    @classmethod
    def _fetch_from_vault(cls, secret_name: str) -> str:
        """
        Placeholder abstraction for fetching decrypted secrets from the Supabase Vault.
        Once the Postgres RPC 'get_decrypted_secret' is scaffolded, this will securely
        lookup keys at runtime instead of relying on the local .env.
        """
        raise NotImplementedError(
            f"Vault lookup for {secret_name} failed. Please ensure the key is present in your local .env file."
        )

settings = Settings()
