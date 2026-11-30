#!/usr/bin/env python3
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from webapp.env import load_env

load_env(ROOT / ".env")

required = (
    "CHAOXING_SECRET_KEY",
    "CHAOXING_ENCRYPTION_KEY",
    "CHAOXING_ADMIN_USER",
    "CHAOXING_DATA_DIR",
)
missing = [name for name in required if not os.environ.get(name)]
if missing:
    raise SystemExit("Missing settings: " + ", ".join(missing) + ". Run ./venv/bin/python setup.py")

db_path = Path(os.environ["CHAOXING_DATA_DIR"]).expanduser() / "chaoxing_web.db"
if not db_path.exists() and not os.environ.get("CHAOXING_ADMIN_PASSWORD"):
    raise SystemExit("CHAOXING_ADMIN_PASSWORD is required for the first start")

try:
    from cryptography.fernet import Fernet
    Fernet(os.environ["CHAOXING_ENCRYPTION_KEY"].encode())
except Exception as exc:
    raise SystemExit(f"Invalid CHAOXING_ENCRYPTION_KEY: {exc}")

data_dir = Path(os.environ["CHAOXING_DATA_DIR"]).expanduser()
data_dir.mkdir(parents=True, exist_ok=True)
probe = data_dir / ".write-test"
try:
    probe.write_text("ok", encoding="ascii")
finally:
    probe.unlink(missing_ok=True)

print("Configuration OK")
