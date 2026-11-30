# Changelog

All notable changes to this project are documented here.

## [1.1.0] - 2026-11-30

### Added

- Multi-user WebUI with administrator controls, configuration profiles, course discovery, task isolation, and audit logs.
- Per-profile daily run windows interpreted in `Asia/Shanghai`, including `14:00-15:00` and `17:00-17:30` style schedules.
- Single-user Windows desktop UI with account-based course loading, AI answering, option-level help, notifications, and task history.
- AI and SiliconFlow configuration paths with connection testing and documented credentials.
- GitHub CI for Linux and Windows, plus a manual Windows EXE build workflow.

### Changed

- Consolidated displayed task, audit, worker, and history timestamps on Beijing time.
- Kept desktop configuration compact and excluded WebUI login, multi-user, multi-profile, and scheduling features.
- Removed `pip install .` guidance because `setup.py` is an interactive deployment configuration tool.
- Synchronized project metadata to version `1.1.0`.

### Fixed

- Restored automatic completion-question answering after the upstream port.
- Added completion-aware video handling and bounded verification retries.
- Prevented known secret-bearing configuration and runtime files from entering source control.

Earlier release notes are available in `RELEASE_NOTES_1.0.md`, `RELEASE_NOTES_1.1.md`, and `RELEASE_NOTES_PR650.md`.
