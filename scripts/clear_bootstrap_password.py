#!/usr/bin/env python3
from pathlib import Path

root = Path(__file__).resolve().parent.parent
env_file = root / ".env"
db_file = root / "var" / "chaoxing_web.db"
if not env_file.exists() or not db_file.exists():
    raise SystemExit(0)

lines = env_file.read_text(encoding="utf-8").splitlines()
updated = [line for line in lines if not line.startswith("CHAOXING_ADMIN_PASSWORD=")]
if len(updated) != len(lines):
    env_file.write_text("\n".join(updated) + "\n", encoding="utf-8")
    env_file.chmod(0o600)
    print("Removed the bootstrap administrator password from .env")
