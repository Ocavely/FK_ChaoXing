# Changelog

All notable changes to this project are documented here.

## Unreleased

- Added a queue for manually requested runs, with pause, resume, defer and cancel controls, plus an administrator-wide view.
- Keep manually enabled queues active through successful launches and missed Beijing-time windows until paused or removed.
- Redesign the responsive WebUI workspace, task records, queue, settings, account forms and administration.

## [1.1.0] - 2026-11-30

### Added

- Multi-user WebUI with administrator controls, configuration profiles, course discovery, task isolation, and audit logs.
- Per-profile daily run windows interpreted in `Asia/Shanghai`, including `14:00-15:00` and `17:00-17:30` style schedules. Saving a window never creates a task; a manual start outside the window creates one waiting request for the next window.
- Per-profile task locking and schedule gating prevent the same account configuration from running concurrently; manual starts outside configured windows wait for the next scheduled window.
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
