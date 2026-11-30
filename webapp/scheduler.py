import json
import os
import secrets
import sqlite3
import subprocess
import sys
import threading
import time
import shutil
from datetime import datetime
from pathlib import Path

from flask import current_app

from api.timeutil import BEIJING, beijing_now

from .db import execute, query_all, query_one, transaction, utcnow


def parse_windows(value):
    windows = []
    bounds = []
    for raw in (value or "").replace(",", "\n").splitlines():
        raw = raw.strip()
        if not raw:
            continue
        try:
            start, end = [part.strip() for part in raw.split("-", 1)]
            start_time = datetime.strptime(start, "%H:%M").time()
            end_time = datetime.strptime(end, "%H:%M").time()
        except ValueError as exc:
            raise ValueError(f"无效时段：{raw}，请使用 HH:MM-HH:MM") from exc
        if start_time >= end_time:
            raise ValueError(f"时段结束时间必须晚于开始时间：{raw}")
        if any(start_time < old_end and old_start < end_time for old_start, old_end in bounds):
            raise ValueError(f"运行时段不能重叠：{raw}")
        bounds.append((start_time, end_time))
        windows.append([start_time.strftime("%H:%M"), end_time.strftime("%H:%M")])
    if len(windows) > 24:
        raise ValueError("每天最多配置 24 个运行时段")
    return windows


def _claim_window(schedule_id, run_date, window_index):
    try:
        execute(
            "INSERT INTO schedule_runs(schedule_id,run_date,window_index,created_at) VALUES(?,?,?,?)",
            (schedule_id, run_date, window_index, utcnow()),
        )
        return True
    except sqlite3.IntegrityError:
        return False


def _start_scheduled_task(user_id, profile_id):
    from .config_service import load_profile, validate_config, write_ini

    profile, config = load_profile(user_id, profile_id)
    validate_config(config)
    user_dir = Path(current_app.config["USER_DATA_DIR"]) / str(user_id)
    user_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    log_dir = user_dir / "logs"
    log_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    with transaction() as db:
        active = db.execute(
            "SELECT COUNT(*) FROM tasks WHERE user_id=? AND status IN ('queued','running','stopping')",
            (user_id,),
        ).fetchone()[0]
        max_active = db.execute("SELECT max_active_tasks FROM users WHERE id=?", (user_id,)).fetchone()[0]
        if active >= max_active:
            raise ValueError("用户活动任务配额已满")
        snapshot = {
            "jobs": config["common"]["jobs"],
            "speed": config["common"]["speed"],
            "video_mode": config["common"]["video_mode"],
            "courses": config["common"]["course_list"],
            "provider": config["tiku"].get("provider", ""),
            "profile_id": profile_id,
            "profile_name": profile["name"],
            "scheduled": True,
        }
        cursor = db.execute(
            "INSERT INTO tasks(user_id,status,config_snapshot,fingerprint,profile_id,log_path,created_at) "
            "VALUES(?,?,?,?,?,?,?)",
            (user_id, "queued", json.dumps(snapshot, ensure_ascii=False),
             secrets.token_hex(32), profile_id, "", utcnow()),
        )
        task_id = cursor.lastrowid
        log_path = log_dir / f"task-{task_id}.log"
        db.execute("UPDATE tasks SET log_path=? WHERE id=?", (str(log_path), task_id))

    work_dir = user_dir / f"run-{task_id}"
    try:
        work_dir.mkdir(mode=0o700)
        resource_source = Path(current_app.config["PROJECT_ROOT"]) / "resource"
        try:
            (work_dir / "resource").symlink_to(resource_source, target_is_directory=True)
        except OSError:
            shutil.copytree(resource_source, work_dir / "resource")
        write_ini(config, work_dir / "config.ini")
        (work_dir / "environment.json").write_text(
            json.dumps({"task_id": task_id, "scheduled": True}), encoding="utf-8"
        )
        cookies = config["common"].get("cookies", "").strip()
        if cookies:
            cookie_path = work_dir / "cookies.txt"
            cookie_path.write_text(cookies, encoding="utf-8")
            cookie_path.chmod(0o600)
        runner = Path(current_app.root_path).parent / "webapp" / "task_runner.py"
        process = subprocess.Popen(
            [sys.executable, str(runner), str(task_id), current_app.config["DATABASE"],
             current_app.config["PROJECT_ROOT"], str(work_dir), str(log_path)],
            cwd=current_app.config["PROJECT_ROOT"], start_new_session=True,
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            close_fds=True,
            env={**os.environ, "TZ": "Asia/Shanghai",
                 "CHAOXING_USER_AGENT": config["common"].get("user_agent", "").strip()},
        )
    except Exception:
        execute("UPDATE tasks SET status='failed',finished_at=? WHERE id=?", (utcnow(), task_id))
        raise
    execute("UPDATE tasks SET status='running',pid=?,started_at=? WHERE id=?",
            (process.pid, utcnow(), task_id))
    return task_id


def run_due_schedules(app, now=None):
    local_now = beijing_now() if now is None else now
    if local_now.tzinfo is None:
        # 旧调用方传入的是北京时间墙上时间；保持兼容。
        local_now = local_now.replace(tzinfo=BEIJING)
    local_now = local_now.astimezone(BEIJING)
    clock = local_now.strftime("%H:%M")
    run_date = local_now.date().isoformat()
    schedules = query_all(
        "SELECT s.*, u.is_active FROM task_schedules s JOIN users u ON u.id=s.user_id "
        "WHERE s.enabled=1 AND u.is_active=1"
    )
    started = []
    for schedule in schedules:
        for index, (start, end) in enumerate(json.loads(schedule["windows"] or "[]")):
            if start <= clock < end and _claim_window(schedule["id"], run_date, index):
                try:
                    task_id = _start_scheduled_task(schedule["user_id"], schedule["profile_id"])
                except Exception as exc:
                    execute(
                        "DELETE FROM schedule_runs WHERE schedule_id=? AND run_date=? AND window_index=?",
                        (schedule["id"], run_date, index),
                    )
                    app.logger.exception("Scheduled task failed to start: %s", exc)
                    continue
                execute(
                    "UPDATE schedule_runs SET task_id=? WHERE schedule_id=? AND run_date=? AND window_index=?",
                    (task_id, schedule["id"], run_date, index),
                )
                started.append(task_id)
    return started


def scheduler_loop(app, interval=30):
    while True:
        try:
            with app.app_context():
                run_due_schedules(app)
        except Exception:
            app.logger.exception("Schedule polling failed")
        time.sleep(interval)


def start_scheduler(app):
    if app.testing:
        return None
    thread = threading.Thread(target=scheduler_loop, args=(app,), name="task-scheduler", daemon=True)
    thread.start()
    return thread
