import os
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")
DATABASE = ROOT / os.getenv("DEMO_DATABASE", "registry.sqlite3")
STORAGE = ROOT / os.getenv("DEMO_STORAGE_DIR", ".")
PUBLIC_URL = os.getenv("DEMO_PUBLIC_URL", "").rstrip("/")
HOST = os.getenv("DEMO_HOST", "127.0.0.1")
PORT = int(os.getenv("DEMO_PORT", "8000"))
MAX_PHOTO_BYTES = 5 * 1024 * 1024
