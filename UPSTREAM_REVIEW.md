# Upstream Review

Reviewed on 2026-11-04 against the local `chaoxing-main` copy and the open pull requests listed by `Samueli924/chaoxing`.

The open list contained 16 PRs. The live mergeability check reported #650, #648, #644, #643, and #642 as `clean`; #647 and #646 were mergeable but `unstable`. GitHub rate-limited the remaining per-PR status requests, so this review does not claim their mergeability was confirmed.

## Local Source Comparison

Neither project directory contains Git metadata, so a branch or merge-base comparison was not available. Common source files were compared by SHA-256 and size; changed files were then reviewed by area. The local project is not a clean derivative of the local upstream snapshot:

- `main.py` differs substantially and contains the local course-selection guard, runtime options, and learning-count workflow.
- `api/base.py` and `api/answer.py` have large, overlapping changes; replacing either file wholesale would discard local video, task, and answer-provider behavior.
- The local project adds its own Flask application, authentication, task runner, scheduler, deployment files, and Windows single-user packaging.
- The upstream WebUI PRs therefore were not overlaid on the existing application.

## Pull Request Decisions

| PR | Assessment |
| --- | --- |
| [#650](https://github.com/Samueli924/chaoxing/pull/650) | Selectively adapted for CLI, Web config, and Windows desktop as opt-in `force_video_time`. Completed task/non-task audio/video cards are revisited, playback starts with a 0-second heartbeat, and live/non-media cards stay excluded. Periodic playback heartbeats use a 30-58 second interval. Task media still requires `isPassed`; final confirmation and 403 retries remain bounded. After 403 recovery, the mode keeps local playback progress instead of adopting historical server progress. The local final-report convention was retained; the PR's reading-duration/learning-count change and course-order refactor were excluded. Offline tests cover parsing, playback, account/Cookie course discovery, and Web configuration. |
| [#648](https://github.com/Samueli924/chaoxing/pull/648) | Deferred. Answer-option resolution changes cache validation, provider batch contracts, and fallback behavior across `api/answer.py` and `api/base.py`; not a safe file-level transplant. |
| [#647](https://github.com/Samueli924/chaoxing/pull/647) | Not overlaid. It introduces a different WebUI architecture while this project already has a Flask dashboard, authentication, task isolation, and scheduling. |
| [#646](https://github.com/Samueli924/chaoxing/pull/646) | Adapted. Normal resume positions at or beyond video duration now reset to zero, including refreshed 403 metadata. Added boundary regression tests. |
| [#644](https://github.com/Samueli924/chaoxing/pull/644) | Deferred as a separate feature. The local CLI currently declares `--auto-sign`, but does not yet run sign-in behavior; this PR requires a dedicated integration and mocked API test pass. |
| [#643](https://github.com/Samueli924/chaoxing/pull/643) | Existing equivalent found: AI response handling already falls back to `reasoning_content` when the normal content body is empty. |
| [#642](https://github.com/Samueli924/chaoxing/pull/642) | Already adapted in the previous work: unmatched explicit course IDs raise instead of silently selecting every course. |
| [#640](https://github.com/Samueli924/chaoxing/pull/640) | Deferred. Multimodal questions add image extraction, remote image handling, and answer-safety behavior requiring dedicated fixtures and network-safety tests. |
| [#639](https://github.com/Samueli924/chaoxing/pull/639) | Draft and architectural in scope; replaces or restructures many existing modules, so it is not suitable for piecemeal overlay. |
| [#638](https://github.com/Samueli924/chaoxing/pull/638) | Wheel-install resource handling is not directly applicable to the current PyInstaller EXE, which bundles `resource` and resolves it from the frozen application. |
| [#637](https://github.com/Samueli924/chaoxing/pull/637) | Existing equivalent found: local `api/log_redaction.py` redacts credentials in structured log records. |
| [#635](https://github.com/Samueli924/chaoxing/pull/635) | Deferred. The Yanxi provider has a fragile response path; this resilience change should be ported with the complete malformed-response/retry test matrix. |
| [#634](https://github.com/Samueli924/chaoxing/pull/634) | Not overlaid. It is another standalone WebGUI implementation and overlaps the project's existing Flask app. |
| [#633](https://github.com/Samueli924/chaoxing/pull/633) | Deferred. Configurable `json_mode` and `extra_body` require coordinated config/UI and provider compatibility tests; current DeepSeek V4 handling is endpoint-specific. |
| [#631](https://github.com/Samueli924/chaoxing/pull/631) | Adapted. Chinese `、` is no longer treated as a multiple-answer delimiter by the single-answer validator; regression tests added. |
| [#630](https://github.com/Samueli924/chaoxing/pull/630) | Deferred. Broad task-center/runtime rewrite touching dozens of modules and tests; selective behavior review is required before adopting any piece. |

The review deliberately records non-applied PRs rather than describing them as merged. #650 was reviewed against its two-commit patch and adapted selectively rather than merged wholesale. The strongest next candidates for an isolated follow-up are #635 and #648, each with its full upstream test matrix adapted to the local provider and answer contracts.
