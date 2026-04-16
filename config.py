"""
Global configuration loaded from environment variables.
Copy .env.example -> .env and fill in your keys.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# ── Directories ───────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).parent
OUTPUT_DIR = BASE_DIR / os.getenv("OUTPUT_DIR", "output")
CREDENTIALS_DIR = BASE_DIR / "credentials"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
CREDENTIALS_DIR.mkdir(parents=True, exist_ok=True)

# ── Web Search ────────────────────────────────────────────────────────────────
SERPAPI_KEY = os.getenv("SERPAPI_KEY", "")
GOOGLE_CSE_KEY = os.getenv("GOOGLE_CSE_KEY", "")
GOOGLE_CSE_CX = os.getenv("GOOGLE_CSE_CX", "")

# ── Anthropic ─────────────────────────────────────────────────────────────────
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
CLAUDE_MODEL = "claude-sonnet-4-6"

# ── Google Sheets ─────────────────────────────────────────────────────────────
GOOGLE_AUTH_METHOD = os.getenv("GOOGLE_AUTH_METHOD", "service_account")
GOOGLE_SERVICE_ACCOUNT_JSON = BASE_DIR / os.getenv(
    "GOOGLE_SERVICE_ACCOUNT_JSON", "credentials/service_account.json"
)
GOOGLE_SPREADSHEET_ID = os.getenv("GOOGLE_SPREADSHEET_ID", "")

# ── Image / SNS ───────────────────────────────────────────────────────────────
SNS_IMAGE_WIDTH = int(os.getenv("SNS_IMAGE_WIDTH", "1200"))
SNS_IMAGE_HEIGHT = int(os.getenv("SNS_IMAGE_HEIGHT", "630"))
LANGUAGE = os.getenv("LANGUAGE", "ja")

# ── Sheet names ───────────────────────────────────────────────────────────────
SHEET_SEARCH_RESULTS = "検索結果"
SHEET_SNS_POSTS = "SNS投稿文"
SHEET_PROPOSAL = "戦略提案"
