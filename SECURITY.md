# Security Policy

## Supported Versions

Security fixes target the latest maintained release and the current `main` branch. Older release archives may not receive updates.

## Reporting a Vulnerability

Do not open a public issue containing passwords, cookies, API keys, `.env` contents, database files, task logs, or account identifiers. Use GitHub's private Security Advisory flow for the repository when available.

Include a concise description, affected version or commit, reproduction steps, and the security impact. Remove or replace all live credentials before sharing logs.

## Deployment Guidance

- Keep `.env`, `var/`, `config.ini`, `cookies.txt`, and AI credentials private.
- Back up `.env` and `var/` together because encrypted user configuration depends on the Fernet key in `.env`.
- Set `CHAOXING_COOKIE_SECURE=1` only when the WebUI is served through HTTPS.
- Rotate credentials immediately if a configuration file, cookie, API key, or database is exposed.
- Review dependency and GitHub Actions update pull requests before deployment.
