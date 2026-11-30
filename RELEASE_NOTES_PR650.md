# 2026-11-04: Selective PR #650 Port And Desktop Update

## Media

- Added opt-in `force_video_time` to CLI, Web configuration, and desktop settings.
- Revisit completed task/non-task media, including audio and property-nested media identifiers.
- Send an initial 0-second heartbeat, then periodic playback heartbeats; ignore early completion until reaching the media end.
- Keep local progress across 403 recovery and keep final-confirmation and recovery attempts bounded.
- Require server `isPassed` for task media. Non-task media can finish locally only after playback reaches the end and the server indicates no task limit.
- A run with failed chapters no longer emits an all-courses-completed message or starts the follow-up learning-count stage; it exits through the existing error path.
- Preserve the existing video-only `replay_all` behavior. Reading-duration/count changes and course-order changes in upstream #650 are not included.

## Windows Single User

- Removed desktop scheduling controls, polling, and schedule template fields. Web scheduling remains available and unchanged.
- Added account/Cookie course discovery with a multi-select course picker and saved course IDs.
- Both source mode and EXE use the same `solo.py` worker entry point.
- Windowed workers return course results through a temporary JSON file and task output through a temporary log, without depending on Windows GUI stdout handles.
- Closing or stopping terminates the worker tree; temporary results and task logs are cleaned.
- One local configuration, no Flask service, no multi-user features, no desktop scheduler.

## Verification

- Regression tests, native Tk interaction checks, screenshots, and desktop capability rollback are recorded in `verification/pr650-desktop`.
- Account login and course decoding use mocked HTTP fixtures in tests; no real platform credentials were supplied.
- Real-account login and server-side learning-time accumulation are not claimed verified.
