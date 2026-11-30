import os
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from api.timeutil import beijing_now


os.environ["TZ"] = "Asia/Shanghai"
if hasattr(time, "tzset"):
    time.tzset()


def now():
    return beijing_now().isoformat(timespec="seconds")


def update(db_path, task_id, status, exit_code=None):
    with sqlite3.connect(db_path, timeout=10) as db:
        db.execute("PRAGMA journal_mode=WAL")
        db.execute(
            "UPDATE tasks SET status=?, exit_code=?, finished_at=? "
            "WHERE id=? AND status IN ('queued','running')",
            (status, exit_code, now(), task_id),
        )
        db.commit()


def main():
    task_id = int(sys.argv[1])
    db_path = Path(sys.argv[2]).resolve()
    project_root = Path(sys.argv[3]).resolve()
    work_dir = Path(sys.argv[4]).resolve()
    log_path = Path(sys.argv[5]).resolve()
    config_path = work_dir / "config.ini"
    exit_code = 1
    try:
        with log_path.open("a", encoding="utf-8", buffering=1) as log:
            log.write(f"[{now()}] WebUI task runner started\n")
            process = subprocess.run(
                [sys.executable, "-u", str(project_root / "main.py"), "-c", str(config_path)],
                cwd=work_dir,
                stdin=subprocess.DEVNULL,
                stdout=log,
                stderr=subprocess.STDOUT,
                env={
                    **os.environ,
                    "PYTHONPATH": str(project_root),
                    "PYTHONUNBUFFERED": "1",
                    "CHAOXING_NONINTERACTIVE": "1",
                    "CHAOXING_TASK_DIR": str(work_dir),
                    "TMPDIR": str(work_dir),
                    "XDG_CACHE_HOME": str(work_dir / ".cache"),
                },
            )
            exit_code = process.returncode
        update(db_path, task_id, "success" if exit_code == 0 else "failed", exit_code)
    except BaseException as exc:
        with log_path.open("a", encoding="utf-8") as log:
            log.write(f"[{now()}] runner error: {type(exc).__name__}: {exc}\n")
        update(db_path, task_id, "failed", exit_code)
    finally:
        for sensitive_path in (config_path, work_dir / "cookies.txt", work_dir / "cache.json"):
            try:
                sensitive_path.unlink(missing_ok=True)
            except OSError:
                pass


if __name__ == "__main__":
    main()
