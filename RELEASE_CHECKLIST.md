# Release checklist

- [x] Standalone Python + tmux deployment; no control panel required.
- [x] Waitress service runner with HTTP readiness check.
- [x] `.env` generated locally; secrets and `var/` excluded from release archive.
- [x] User isolation for encrypted config, cookies, work directories, logs, and tasks.
- [x] Per-task environment ID, isolated Cookie/cache/temp directories, and cleanup on exit.
- [x] No browser fingerprint spoofing: this is an HTTP client with no Canvas/WebGL/WebGPU runtime.
- [x] CSRF, login rate limiting, role checks, security headers, and health endpoint.
- [x] Course discovery and selection UI with current-form credentials.
- [x] User task filtering, pagination, live log, stop, and retry.
- [x] Admin user search, config status, invitation management, task stop/delete/log cleanup, and audit log.
- [x] Non-interactive task runner; no `input()` prompt in WebUI background jobs.
- [x] Multi-account profiles: maximum 10 active profiles per user.
- [x] Active task quota: maximum 5 queued/running/stopping tasks per user, enforced transactionally.
- [x] Tasks bind to a profile ID/name while retaining an immutable launch snapshot.
- [x] Admin profile inventory, per-profile activity, per-user task quota, and safe profile disable.
- [x] Per-user adjustable quotas within system limits (profiles <= 10, active tasks <= 5).
- [x] Profile diagnosis API without exposing secrets.
- [x] Daily backup/cleanup scripts and systemd service/timer templates.
- [x] Per-profile HTTP User-Agent override; no browser fingerprint spoofing.
- [x] Duplicate default profile migration and selection fix.
- [x] 1.1 automated test suite passing in the validation environment.

## Deployment safety

Preserve `.env`, `var/`, and `venv/` during upgrades. Back up `var/chaoxing_web.db`, `var/users/`, and the Fernet encryption key before changing code. Do not expose `.env`, task logs, or the `var/` directory through a web server.
