"""Central config. All secrets come from ../.env (never hard-code keys)."""
import os
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

OUTPUT_DIR = ROOT / "output"
TEMP_DIR = ROOT / "temp_assets"
DB_PATH = ROOT / "production_log.db"
SECRETS_DIR = ROOT / "secrets"          # OAuth tokens live here (git-ignore it)
for d in (OUTPUT_DIR, TEMP_DIR, SECRETS_DIR):
    d.mkdir(exist_ok=True)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

YOUTUBE_CLIENT_ID = os.getenv("YOUTUBE_CLIENT_ID")
YOUTUBE_CLIENT_SECRET = os.getenv("YOUTUBE_CLIENT_SECRET")
YOUTUBE_API_KEY = os.getenv("YOUTUBE_API_KEY")

# Unified D:\ Drive Autonomous Vault (mirrors all outputs, catalogs, ChatGPT memory & Flipkart packs)
VAULT_ROOT = Path(os.getenv("HARMIS_VAULT_DIR", r"D:\Harmis-Autonomous-OS"))
DRIVE_VAULT_DIR = VAULT_ROOT / "Drive_Vault"
for _vd in (VAULT_ROOT, DRIVE_VAULT_DIR):
    try:
        _vd.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass

# Official Instagram Graph API (Professional account + Meta app)
IG_USER_ID = os.getenv("IG_USER_ID")
IG_ACCESS_TOKEN = os.getenv("IG_ACCESS_TOKEN")
IG_GRAPH = os.getenv("IG_GRAPH_VERSION", "v21.0")

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

# Voice: Hinglish male narrator. Alternatives: hi-IN-SwaraNeural, en-IN-PrabhatNeural
TTS_VOICE = os.getenv("TTS_VOICE", "hi-IN-MadhurNeural")
TTS_RATE = os.getenv("TTS_RATE", "+18%")

W, H, FPS = 1080, 1920, 30
