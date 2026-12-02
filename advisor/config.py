"""Central configuration. Reads settings from environment variables / .env."""
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

DB_PATH = Path(os.getenv("DB_PATH", str(BASE_DIR / "data" / "startup_advisor.db")))
DEFAULT_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
APP_NAME = "AI Startup Strategy Advisor"

_PLACEHOLDERS = {"", "your_groq_api_key_here", "your-api-key", "changeme"}


def clean_key(key):
    """Return a usable API key or '' when missing / placeholder."""
    key = (key or "").strip()
    return "" if key.lower() in _PLACEHOLDERS else key


def get_api_key() -> str:
    return clean_key(os.getenv("GROQ_API_KEY", ""))
