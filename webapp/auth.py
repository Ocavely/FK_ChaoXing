import functools
import hashlib
import re
import secrets
import sqlite3
import time
from collections import defaultdict, deque

from flask import Blueprint, abort, current_app, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from .db import audit, execute, query_one, transaction, utcnow

auth_bp = Blueprint("auth", __name__)
_ATTEMPTS = defaultdict(deque)
USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{3,32}$")


def validate_password(password):
    if len(password or "") < 10:
        return "密码至少需要 10 位"
    if not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        return "密码必须同时包含字母和数字"
    return None


def login_required(view):
    @functools.wraps(view)
    def wrapped(**kwargs):
        if g.user is None:
            return redirect(url_for("auth.login", next=request.full_path))
        if not g.user["is_active"]:
            session.clear()
            abort(403)
        return view(**kwargs)
    return wrapped


def admin_required(view):
    @functools.wraps(view)
    @login_required
    def wrapped(**kwargs):
        if g.user["role"] != "admin":
            abort(403)
        return view(**kwargs)
    return wrapped


def _client_key():
    return request.remote_addr or "unknown"


def _rate_limited():
    now = time.time()
    attempts = _ATTEMPTS[_client_key()]
    while attempts and attempts[0] < now - 900:
        attempts.popleft()
    return len(attempts) >= 8


@auth_bp.before_app_request
def load_user_and_csrf():
    user_id = session.get("user_id")
    g.user = query_one("SELECT * FROM users WHERE id=?", (user_id,)) if user_id else None
    session.setdefault("csrf_token", secrets.token_urlsafe(32))
    if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        supplied = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token")
        if not supplied or not secrets.compare_digest(supplied, session["csrf_token"]):
            if request.endpoint == "auth.login":
                session.clear()
                flash("登录页面已过期，请刷新后重新提交", "error")
                return redirect(url_for("auth.login"))
            abort(400, "CSRF token invalid")
    if (g.user and g.user["must_change_password"] and request.endpoint not in
            {"auth.change_password", "auth.logout", "static"}):
        return redirect(url_for("auth.change_password"))


@auth_bp.route("/login", methods=("GET", "POST"))
def login():
    if g.user:
        return redirect(url_for("dashboard.index"))
    if request.method == "POST":
        if _rate_limited():
            flash("登录尝试过多，请 15 分钟后重试", "error")
            return render_template("login.html"), 429
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = query_one("SELECT * FROM users WHERE username=?", (username,))
        if not user or not user["is_active"] or not check_password_hash(user["password_hash"], password):
            _ATTEMPTS[_client_key()].append(time.time())
            audit("login_failed", "user", user["id"] if user else None, {"username": username}, ip_address=request.remote_addr)
            flash("用户名或密码错误", "error")
        else:
            session.clear()
            session["user_id"] = user["id"]
            session["csrf_token"] = secrets.token_urlsafe(32)
            execute("UPDATE users SET last_login_at=? WHERE id=?", (utcnow(), user["id"]))
            audit("login", "user", user["id"], actor_user_id=user["id"], ip_address=request.remote_addr)
            if user["must_change_password"]:
                return redirect(url_for("auth.change_password"))
            return redirect(url_for("dashboard.index"))
    return render_template("login.html")


@auth_bp.route("/register", methods=("GET", "POST"))
def register():
    if g.user:
        return redirect(url_for("dashboard.index"))
    if request.method == "POST":
        if _rate_limited():
            flash("尝试次数过多，请稍后再试", "error")
            return render_template("register.html"), 429
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        code = request.form.get("invite_code", "").strip()
        error = validate_password(password)
        if not USERNAME_RE.fullmatch(username):
            error = "用户名需为 3-32 位字母、数字、点、下划线或短横线"
        if not code or len(code) > 128:
            error = "邀请码无效或已失效"
        if error:
            flash(error, "error")
        else:
            code_hash = hashlib.sha256(code.encode()).hexdigest()
            try:
                with transaction() as db:
                    invite = db.execute(
                        "SELECT id FROM invite_codes WHERE code=? AND is_active=1 "
                        "AND used_count<max_uses AND (expires_at IS NULL OR expires_at>?)",
                        (code_hash, utcnow()),
                    ).fetchone()
                    if not invite:
                        raise ValueError("邀请码无效或已失效")
                    cursor = db.execute(
                        "INSERT INTO users(username,password_hash,role,created_at) VALUES(?,?,'user',?)",
                        (username, generate_password_hash(password), utcnow()),
                    )
                    db.execute("UPDATE invite_codes SET used_count=used_count+1 WHERE id=?", (invite["id"],))
                audit("invite_registered", "user", cursor.lastrowid,
                      {"invite_id": invite["id"]}, ip_address=request.remote_addr)
                flash("注册成功，请登录", "success")
                return redirect(url_for("auth.login"))
            except sqlite3.IntegrityError:
                flash("用户名已被使用", "error")
            except ValueError as exc:
                flash(str(exc), "error")
            _ATTEMPTS[_client_key()].append(time.time())
    return render_template("register.html")


@auth_bp.post("/logout")
@login_required
def logout():
    audit("logout", "user", g.user["id"], actor_user_id=g.user["id"], ip_address=request.remote_addr)
    session.clear()
    return redirect(url_for("auth.login"))


@auth_bp.route("/change-password", methods=("GET", "POST"))
@login_required
def change_password():
    if request.method == "POST":
        current = request.form.get("current_password", "")
        new_password = request.form.get("new_password", "")
        error = validate_password(new_password)
        if not check_password_hash(g.user["password_hash"], current):
            error = "当前密码错误"
        if error:
            flash(error, "error")
        else:
            execute("UPDATE users SET password_hash=?, must_change_password=0 WHERE id=?", (generate_password_hash(new_password), g.user["id"]))
            audit("password_changed", "user", g.user["id"], actor_user_id=g.user["id"], ip_address=request.remote_addr)
            flash("密码已更新", "success")
            return redirect(url_for("dashboard.index"))
    return render_template("change_password.html")
