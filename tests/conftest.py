"""
Sets dummy credentials before any test module imports src.config, since
Settings reads os.environ at class-definition time (import time). Using
setdefault means a real local .env (loaded via python-dotenv inside
src.config) won't be silently overridden if one happens to be present.
"""
import os

os.environ.setdefault("TAVILY_API_KEY", "test-tavily-key")
os.environ.setdefault("ALPACA_API_KEY", "test-alpaca-key")
os.environ.setdefault("ALPACA_SECRET_KEY", "test-alpaca-secret")
os.environ.setdefault("GOOGLE_API_KEY", "test-google-key")
os.environ.setdefault("SUPABASE_URL", "https://test.supabase.co")
os.environ.setdefault("SUPABASE_SERVICE_ROLE_KEY", "test-service-role-key")
os.environ.setdefault("DATABASE_URL", "postgresql://test:test@localhost:5432/test")
os.environ.setdefault("SUPABASE_JWT_SECRET", "test-jwt-secret")
