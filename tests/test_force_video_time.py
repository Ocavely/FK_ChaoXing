import json
import itertools
import sys
import unittest
from unittest.mock import Mock, patch

from api.base import Chaoxing, SessionManager, StudyResult
from api.decode import _process_attachment_cards, decode_course_card
from main import init_config, parse_args, process_job


def _card(card_type, *, passed=True, job=True, name=None, live=False):
    property_data = {
        "mid": f"mid-{card_type}",
        "objectid": f"object-{card_type}",
        "name": name or card_type,
    }
    if live:
        property_data["liveId"] = "live-1"
    return {
        "type": card_type,
        "isPassed": passed,
        "job": job,
        "jobid": f"job-{card_type}",
        "mid": f"mid-{card_type}",
        "objectId": f"object-{card_type}",
        "property": property_data,
    }


class ForceVideoTimeDecodeTests(unittest.TestCase):
    def test_cli_exposes_opt_in_mode(self):
        with patch.object(sys, "argv", ["main.py", "--force-video-time"]):
            self.assertTrue(parse_args().force_video_time)

    def test_cli_flag_overrides_config_false(self):
        with patch.object(sys, "argv", ["main.py", "-c", "test.ini", "--force-video-time"]), \
             patch("main.load_config_from_file", return_value=({"force_video_time": False}, {}, {})):
            common, _, _, _ = init_config()
        self.assertIs(common["force_video_time"], True)

    def test_mode_includes_completed_media_but_not_completed_non_media_or_live(self):
        cards = [
            _card("video"),
            _card("audio"),
            _card("document"),
            _card("workid"),
            _card("video", live=True),
        ]

        default_jobs = _process_attachment_cards(cards)
        replay_jobs = _process_attachment_cards(cards, force_video_time=True)

        self.assertEqual(default_jobs, [])
        self.assertEqual([job["type"] for job in replay_jobs], ["video", "video"])
        self.assertEqual(
            {job["objectid"] for job in replay_jobs},
            {"object-video", "object-audio"},
        )
        replay_all_jobs = _process_attachment_cards(
            cards, include_completed_videos=True
        )
        self.assertEqual(
            [job["objectid"] for job in replay_all_jobs],
            ["object-video"],
        )

    def test_completed_non_task_audio_uses_property_media_fields(self):
        media = {
            "type": "audio",
            "isPassed": True,
            "job": None,
            "property": {
                "mid": "mid-audio",
                "objectId": "object-audio",
                "_jobid": "job-audio",
                "name": "lecture.mp3",
                "module": "insertAudio",
            },
        }
        html = "<script>mArg=" + json.dumps(
            {"defaults": {"knowledgeid": "k1"}, "attachments": [media]},
            separators=(",", ":"),
        ) + ";</script>"

        jobs, _ = decode_course_card(html, force_video_time=True)

        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]["mid"], "mid-audio")
        self.assertEqual(jobs[0]["objectid"], "object-audio")
        self.assertEqual(jobs[0]["jobid"], "job-audio")
        self.assertFalse(jobs[0]["is_task"])
        self.assertEqual(jobs[0]["media_type"], "Audio")

    def test_invalid_media_is_not_queued(self):
        self.assertEqual(_process_attachment_cards([{
            "type": "audio", "isPassed": True, "property": {"mid": "m"}
        }], force_video_time=True), [])

    def test_audio_uses_audio_endpoint_directly(self):
        client = Mock()
        client.study_video.return_value = StudyResult.SUCCESS
        result = process_job(
            client, {"title": "audio"}, {"type": "video", "jobid": "", "media_type": "Audio"}, {}, 1
        )
        self.assertEqual(result, StudyResult.SUCCESS)
        self.assertEqual(client.study_video.call_args.kwargs["_type"], "Audio")


class ForceVideoTimePlaybackTests(unittest.TestCase):
    class Response:
        status_code = 200
        url = "https://example.invalid/progress"

        def __init__(self, data):
            self.data = data
            self.text = json.dumps(data)

        def json(self):
            return self.data

    class Session:
        headers = {}
        cookies = {}

        def __init__(self, passed=True):
            self.params = []
            self.passed = passed

        def get(self, url, params=None, headers=None):
            if "/ananas/status/" in url:
                return ForceVideoTimePlaybackTests.Response({
                    "status": "success", "dtoken": "token", "crc": "crc",
                    "key": "key", "duration": 100,
                })
            self.params.append(dict(params or {}))
            return ForceVideoTimePlaybackTests.Response({
                "isPassed": self.passed,
                "videoTimeLimit": False,
                "hasJobLimit": True,
            })

    class ProgressBar:
        def __init__(self, *args, **kwargs):
            self.n = 0
            self.leave = False

        def refresh(self):
            pass

        def close(self):
            pass

    def play(self, session, *, job_overrides=None, progress=None, recover=None):
        clock = Mock()
        clock.time.side_effect = itertools.count()
        clock.sleep = Mock()
        client = Chaoxing(force_video_time=True)
        job = {
            "jobid": "task-1", "name": "video", "objectid": "object-1",
            "playTime": 90_000, "otherinfo": "", "rt": "1",
            "attDuration": "", "attDurationEnc": "", "videoFaceCaptureEnc": "",
        }
        job.update(job_overrides or {})
        if progress is not None:
            client.video_progress_log = Mock(side_effect=progress)
        if recover is not None:
            client._recover_after_forbidden = Mock(return_value=recover)

        with patch.object(SessionManager, "get_session", return_value=session), \
             patch.object(client.video_log_limiter, "limit_rate"), \
             patch.object(client, "get_fid", return_value="fid"), \
             patch.object(client, "get_uid", return_value="uid"), \
             patch("api.base.time", clock), \
             patch("api.base.random.uniform", return_value=30), \
             patch("api.base.tqdm", self.ProgressBar):
            result = client.study_video(
                {"courseId": "c", "clazzId": "cl", "cpi": "cpi"},
                job,
                {},
                _speed=1,
            )

        return result, client

    def test_force_mode_starts_at_zero_and_does_not_accept_early_pass(self):
        session = self.Session(passed=True)
        result, _ = self.play(session)
        self.assertEqual(result, StudyResult.SUCCESS)
        self.assertEqual(session.params[0]["playingTime"], 0)
        self.assertEqual(session.params[0]["isdrag"], 0)
        self.assertEqual(session.params[-1]["playingTime"], 100)
        self.assertGreater(len(session.params), 1)

    def test_task_at_full_duration_without_confirmation_times_out(self):
        session = self.Session(passed=False)
        result, _ = self.play(session)
        self.assertEqual(result, StudyResult.TIMEOUT)
        self.assertEqual(
            sum(params["playingTime"] == 100 for params in session.params), 3
        )

    def test_task_does_not_accept_false_job_limit_as_completion(self):
        client = Chaoxing(force_video_time=True)
        session = self.Session(passed=False)
        with patch.object(client, "get_uid", return_value="uid"), \
             patch.object(client.video_log_limiter, "limit_rate"):
            response = self.Response({"hasJobLimit": False, "isPassed": False})
            with patch.object(session, "get", return_value=response):
                passed, _ = client.video_progress_log(
                    session, {"clazzId": "cl", "courseId": "c", "cpi": "cp"},
                    {"jobid": "task", "is_task": True, "objectid": "obj", "rt": "1",
                     "otherinfo": "", "attDuration": "", "attDurationEnc": "",
                     "videoFaceCaptureEnc": ""},
                    {}, "t", 100, 100,
                )
        self.assertFalse(passed)

    def test_403_recovery_keeps_local_full_playback_position(self):
        result, client = self.play(
            self.Session(),
            progress=[(False, 200), (False, 403)] + [(True, 200)] * 10,
            recover={"dtoken": "new", "duration": 100, "playTime": 90_000},
        )
        self.assertEqual(result, StudyResult.SUCCESS)
        calls = client.video_progress_log.call_args_list
        before, after = calls[1].args[6], calls[2].args[6]
        self.assertEqual(before, after)
        self.assertLess(after, 90)
        self.assertEqual(calls[-1].args[6], 100)

    def test_403_retries_are_bounded(self):
        result, client = self.play(
            self.Session(), progress=[(False, 403)] * 10,
            recover={"dtoken": "new", "duration": 100, "playTime": 90_000},
        )
        self.assertEqual(result, StudyResult.FORBIDDEN)
        self.assertEqual(client._recover_after_forbidden.call_count, 2)

    def test_non_200_response_is_not_success(self):
        result, _ = self.play(self.Session(), progress=[(False, 500)])
        self.assertEqual(result, StudyResult.ERROR)


if __name__ == "__main__":
    unittest.main()
