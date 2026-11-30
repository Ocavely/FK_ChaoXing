import json
import os
import signal
import sqlite3
import subprocess
import sys
import hashlib
import secrets
from pathlib import Path

from flask import Blueprint, abort, current_app, flash, g, jsonify, redirect, render_template, request, url_for

from api.log_redaction import redact_text
from api.timeutil import format_beijing
from .auth import login_required
from .config_service import (list_profiles, load_profile, parse_form, public_config,
                              save_profile, write_ini)
from .db import audit, execute, query_all, query_one, transaction, utcnow
from .scheduler import parse_windows


dashboard_bp = Blueprint("dashboard", __name__)
FINAL = {"success", "failed", "stopped"}
ACTIVE = {"queued", "running", "stopping"}


def _pid_alive(pid):
    if not pid:
        return False
    try:
        os.kill(pid, 0)
        return True
    except (ProcessLookupError, PermissionError):
        return False


def _sync_task(task):
    if task and task["status"] in ACTIVE and task["pid"] and not _pid_alive(task["pid"]):
        execute("UPDATE tasks SET status='failed', finished_at=? WHERE id=?", (utcnow(), task["id"]))
        task = query_one("SELECT * FROM tasks WHERE id=?", (task["id"],))
    return task


def _owned_task(task_id, allow_admin=False):
    task = query_one("SELECT tasks.*, users.username FROM tasks JOIN users ON users.id=tasks.user_id WHERE tasks.id=?", (task_id,))
    if not task or (task["user_id"] != g.user["id"] and not (allow_admin and g.user["role"] == "admin")):
        abort(404)
    return _sync_task(task)


@dashboard_bp.get("/")
@login_required
def index():
    status = request.args.get("status", "").strip()
    try:
        page = max(1, int(request.args.get("page", "1")))
    except ValueError:
        page = 1
    per_page = 20
    where = "user_id=?"
    params = [g.user["id"]]
    if status in FINAL | {"queued", "running", "stopping"}:
        where += " AND status=?"
        params.append(status)
    total = query_one(f"SELECT COUNT(*) AS count FROM tasks WHERE {where}", tuple(params))["count"]
    page_params = [*params, per_page, (page - 1) * per_page]
    tasks = query_all(f"SELECT * FROM tasks WHERE {where} ORDER BY id DESC LIMIT ? OFFSET ?", tuple(page_params))
    tasks = [_sync_task(task) for task in tasks]
    stats = {
        "total": query_one("SELECT COUNT(*) AS count FROM tasks WHERE user_id=?", (g.user["id"],))["count"],
        "running": query_one("SELECT COUNT(*) AS count FROM tasks WHERE user_id=? AND status IN ('queued','running','stopping')", (g.user["id"],))["count"],
        "success": query_one("SELECT COUNT(*) AS count FROM tasks WHERE user_id=? AND status='success'", (g.user["id"],))["count"],
        "failed": query_one("SELECT COUNT(*) AS count FROM tasks WHERE user_id=? AND status='failed'", (g.user["id"],))["count"],
    }
    return render_template("dashboard.html", tasks=tasks, stats=stats, status=status, page=page,
                           has_next=page * per_page < total, profiles=list_profiles(g.user["id"]))


@dashboard_bp.route("/settings", methods=("GET", "POST"))
@login_required
def settings():
    profiles = list_profiles(g.user["id"])
    try:
        profile_id = int(request.args.get("profile", request.form.get("profile_id", profiles[0]["id"])))
    except (TypeError, ValueError):
        profile_id = profiles[0]["id"]
    try:
        profile, config = load_profile(g.user["id"], profile_id)
    except ValueError:
        flash("配置不存在", "error")
        profile, config = load_profile(g.user["id"], profiles[0]["id"])
        profile_id = profile["id"]
    if request.method == "POST":
        action = request.form.get("action", "save")
        try:
            if action == "schedule":
                windows = parse_windows(request.form.get("schedule_windows", ""))
                execute(
                    "INSERT INTO task_schedules(user_id,profile_id,windows,enabled,updated_at) VALUES(?,?,?,?,?) "
                    "ON CONFLICT(user_id,profile_id) DO UPDATE SET windows=excluded.windows,"
                    "enabled=excluded.enabled,updated_at=excluded.updated_at",
                    (g.user["id"], profile_id, json.dumps(windows), int(bool(windows)), utcnow()),
                )
                audit("schedule_updated", "profile", profile_id, {"windows": windows},
                      g.user["id"], request.remote_addr)
                flash("定时运行时段已保存", "success")
                return redirect(url_for("dashboard.settings", profile=profile_id))
            if action == "create":
                max_profiles = query_one("SELECT max_profiles FROM users WHERE id=?", (g.user["id"],))["max_profiles"]
                if len(profiles) >= max_profiles:
                    raise ValueError(f"已达到管理员设置的配置档案上限：{max_profiles}")
                name = request.form.get("profile_name", "").strip()
                if not name or len(name) > 40:
                    raise ValueError("配置名称需为 1-40 个字符")
                from .config_service import ensure_default_profile, _fernet, DEFAULT_CONFIG
                now = utcnow()
                encrypted = _fernet().encrypt(json.dumps(DEFAULT_CONFIG, ensure_ascii=False).encode())
                with transaction() as db:
                    current = db.execute("SELECT COUNT(*) FROM config_profiles WHERE user_id=? AND is_active=1", (g.user["id"],)).fetchone()[0]
                    if current >= max_profiles:
                        raise ValueError(f"已达到管理员设置的配置档案上限：{max_profiles}")
                    cursor = db.execute("INSERT INTO config_profiles(user_id,name,encrypted_config,created_at,updated_at) VALUES(?,?,?,?,?)",
                                        (g.user["id"], name, encrypted, now, now))
                audit("profile_created", "profile", cursor.lastrowid, {"name": name}, g.user["id"], request.remote_addr)
                flash(f"配置 {name} 已创建", "success")
                return redirect(url_for("dashboard.settings", profile=cursor.lastrowid))
            if action == "delete":
                active = query_one("SELECT id FROM tasks WHERE profile_id=? AND status IN ('queued','running','stopping')", (profile_id,))
                if active:
                    raise ValueError("该配置仍有活动任务，不能删除")
                if len(profiles) <= 1:
                    raise ValueError("至少保留一个配置")
                execute("UPDATE config_profiles SET is_active=0 WHERE id=? AND user_id=?", (profile_id, g.user["id"]))
                audit("profile_deleted", "profile", profile_id, actor_user_id=g.user["id"], ip_address=request.remote_addr)
                flash("配置已删除", "success")
                return redirect(url_for("dashboard.settings"))
            config = parse_form(request.form, config)
            save_profile(g.user["id"], profile_id, config)
            audit("config_updated", "profile", profile_id, actor_user_id=g.user["id"], ip_address=request.remote_addr)
            flash("配置已安全保存", "success")
            return redirect(url_for("dashboard.settings", profile=profile_id))
        except sqlite3.IntegrityError:
            flash("配置名称已存在", "error")
        except (ValueError, TypeError) as exc:
            flash(str(exc), "error")
    max_profiles = query_one("SELECT max_profiles FROM users WHERE id=?", (g.user["id"],))["max_profiles"]
    schedule = query_one(
        "SELECT windows,enabled FROM task_schedules WHERE user_id=? AND profile_id=?",
        (g.user["id"], profile_id),
    )
    schedule_windows = "\n".join(
        f"{start}-{end}" for start, end in json.loads(schedule["windows"])
    ) if schedule else ""
    return render_template("settings.html", config=public_config(config), profiles=profiles,
                           profile=profile, max_profiles=max_profiles,
                           schedule_windows=schedule_windows)


@dashboard_bp.get("/api/profiles/<int:profile_id>/diagnose")
@login_required
def diagnose_profile(profile_id):
    try:
        profile, config = load_profile(g.user["id"], profile_id)
        common = config["common"]
        tiku = config["tiku"]
        return jsonify({"profile": profile["name"], "checks": {
            "account": bool(common.get("username") and common.get("password")) or bool(common.get("cookies")),
            "cookies": bool(common.get("cookies")),
            "courses": bool(common.get("course_list")),
            "provider": bool(tiku.get("provider")),
            "endpoint": bool(tiku.get("endpoint") or tiku.get("url") or tiku.get("siliconflow_endpoint")),
            "model": bool(tiku.get("model") or tiku.get("siliconflow_model")),
            "api_key": bool(tiku.get("key") or tiku.get("tokens") or tiku.get("siliconflow_key")),
        }})
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 404


@dashboard_bp.route("/api/courses", methods=("GET", "POST"))
@login_required
def discover_courses():
    try:
        profile_id = request.args.get("profile", request.form.get("profile_id"))
        profile, config = load_profile(g.user["id"], int(profile_id) if profile_id else None)
        if request.method == "POST":
            config = parse_form(request.form, config)
        from .course_service import fetch_courses
        courses = fetch_courses(config)
        return jsonify({"courses": courses})
    except Exception as exc:
        current_app.logger.warning("Course discovery failed: %s", exc)
        return jsonify({"error": str(exc)}), 400


@dashboard_bp.post("/tasks")
@login_required
def start_task():
    try:
        profile_id = int(getattr(g, "retry_profile_id", None) or request.form.get("profile_id") or request.args.get("profile") or 0)
    except ValueError:
        profile_id = 0
    try:
        profile, config = load_profile(g.user["id"], profile_id or None)
    except ValueError as exc:
        flash(str(exc), "error")
        return redirect(url_for("dashboard.settings"))
    try:
        from .config_service import validate_config
        validate_config(config)
    except ValueError as exc:
        flash(f"请先完善配置：{exc}", "error")
        return redirect(url_for("dashboard.settings"))
    user_dir = Path(current_app.config["USER_DATA_DIR"]) / str(g.user["id"])
    user_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    log_dir = user_dir / "logs"
    log_dir.mkdir(mode=0o700, exist_ok=True)
    snapshot = {"jobs": config["common"]["jobs"], "speed": config["common"]["speed"],
                "video_mode": config["common"]["video_mode"], "courses": config["common"]["course_list"],
                "provider": config["tiku"].get("provider", "")}
    environment_id = hashlib.sha256(secrets.token_bytes(32)).hexdigest()
    with transaction() as db:
        active = db.execute("SELECT COUNT(*) FROM tasks WHERE user_id=? AND status IN ('queued','running','stopping')", (g.user["id"],)).fetchone()[0]
        max_active = db.execute("SELECT max_active_tasks FROM users WHERE id=?", (g.user["id"],)).fetchone()[0]
        if active >= max_active:
            flash(f"每个用户最多同时运行 {max_active} 个活动任务", "error")
            return redirect(url_for("dashboard.index"))
        cursor = db.execute("INSERT INTO tasks(user_id,status,config_snapshot,fingerprint,profile_id,log_path,created_at) VALUES(?,?,?,?,?,?,?)",
                            (g.user["id"], "queued", json.dumps({**snapshot, "profile_id": profile["id"], "profile_name": profile["name"]}, ensure_ascii=False), environment_id, profile["id"], "", utcnow()))
        task_id = cursor.lastrowid
        log_path = log_dir / f"task-{task_id}.log"
        db.execute("UPDATE tasks SET log_path=? WHERE id=?", (str(log_path), task_id))
    work_dir = user_dir / f"run-{task_id}"
    try:
        work_dir.mkdir(mode=0o700)
        (work_dir / "resource").symlink_to(Path(current_app.config["PROJECT_ROOT"]) / "resource", target_is_directory=True)
        write_ini(config, work_dir / "config.ini")
        (work_dir / "environment.json").write_text(
            json.dumps({"environment_id": environment_id, "task_id": task_id}, ensure_ascii=False),
            encoding="utf-8",
        )
        cookies = config["common"].get("cookies", "").strip()
        if cookies:
            (work_dir / "cookies.txt").write_text(cookies, encoding="utf-8")
            (work_dir / "cookies.txt").chmod(0o600)
        runner = Path(current_app.root_path).parent / "webapp" / "task_runner.py"
        process = subprocess.Popen(
            [sys.executable, str(runner), str(task_id), current_app.config["DATABASE"], current_app.config["PROJECT_ROOT"], str(work_dir), str(log_path)],
            cwd=current_app.config["PROJECT_ROOT"], start_new_session=True, stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True,
            env={**os.environ, "TZ": "Asia/Shanghai",
                 "CHAOXING_USER_AGENT": config["common"].get("user_agent", "").strip()},
        )
    except Exception:
        execute("UPDATE tasks SET status='failed', finished_at=? WHERE id=?", (utcnow(), task_id))
        flash("任务启动失败，请查看系统日志或检查项目权限", "error")
        return redirect(url_for("dashboard.index"))
    execute("UPDATE tasks SET status='running',pid=?,started_at=? WHERE id=?", (process.pid, utcnow(), task_id))
    audit("task_started", "task", task_id, snapshot, g.user["id"], request.remote_addr)
    flash(f"任务 #{task_id} 已启动", "success")
    return redirect(url_for("dashboard.task_detail", task_id=task_id))


@dashboard_bp.post("/tasks/<int:task_id>/retry")
@login_required
def retry_task(task_id):
    task = _owned_task(task_id)
    if task["status"] not in {"failed", "stopped"}:
        flash("只有失败或已停止的任务可以重试", "error")
        return redirect(url_for("dashboard.task_detail", task_id=task_id))
    if not task["profile_id"]:
        flash("旧任务没有绑定配置档案，请从任务总览重新选择配置启动", "error")
        return redirect(url_for("dashboard.task_detail", task_id=task_id))
    flash(f"正在重新启动任务 #{task_id} 的绑定配置", "success")
    g.retry_profile_id = task["profile_id"]
    return start_task()


@dashboard_bp.get("/tasks/<int:task_id>")
@login_required
def task_detail(task_id):
    return render_template("task.html", task=_owned_task(task_id, allow_admin=True))


@dashboard_bp.get("/api/tasks/<int:task_id>")
@login_required
def task_status(task_id):
    task = _owned_task(task_id, allow_admin=True)
    try:
        raw = Path(task["log_path"]).read_bytes()[-65536:].decode("utf-8", errors="replace")
    except OSError:
        raw = "任务日志尚未产生"
    return jsonify({"id": task["id"], "status": task["status"], "exit_code": task["exit_code"],
                    "started_at": format_beijing(task["started_at"], fallback=None),
                    "finished_at": format_beijing(task["finished_at"], fallback=None),
                    "log": redact_text(raw)})


@dashboard_bp.post("/tasks/<int:task_id>/stop")
@login_required
def stop_task(task_id):
    task = _owned_task(task_id, allow_admin=True)
    if task["status"] in ACTIVE and task["pid"] and _pid_alive(task["pid"]):
        execute("UPDATE tasks SET status='stopping' WHERE id=?", (task_id,))
        try:
            os.killpg(task["pid"], signal.SIGTERM)
        except ProcessLookupError:
            pass
        execute("UPDATE tasks SET status='stopped',finished_at=? WHERE id=?", (utcnow(), task_id))
        audit("task_stopped", "task", task_id, actor_user_id=g.user["id"], ip_address=request.remote_addr)
        flash(f"任务 #{task_id} 已停止", "success")
    return redirect(url_for("dashboard.task_detail", task_id=task_id))
