# Contributing

Thanks for improving Chaoxing WebUI and ChaoxingSolo.

## Development Setup

Use Python 3.11-3.13 and create an isolated environment:

```bash
python -m venv venv
source venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

On Windows PowerShell, activate the environment with `.\venv\Scripts\Activate.ps1`.

## Validation

Run the compile check and test suite before opening a pull request:

```bash
python -X utf8 -m compileall -q main.py app.py serve.py api webapp tests
python -X utf8 -m unittest discover -s tests -q
```

Desktop UI tests require Tk. Linux CI runs them under `xvfb-run`; Windows CI runs them directly.

## Repository Boundaries

- `api/` and `main.py` contain shared task execution code.
- `webapp/`, `app.py`, and `serve.py` contain the multi-user WebUI.
- `solo*.py`, `build_windows.ps1`, and `ChaoxingSolo.spec` contain the single-user desktop edition.
- WebUI scheduling is intentionally absent from the desktop edition.
- Keep scheduled windows and displayed timestamps on `Asia/Shanghai`.

## Pull Requests

Keep changes focused, add regression tests for behavior changes, and update user-facing documentation when configuration or workflows change. Do not commit live configuration, cookies, keys, databases, logs, build outputs, or release archives.

By contributing, you agree that your changes are distributed under the repository's GPL-3.0 license.
