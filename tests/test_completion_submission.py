# -*- coding: utf-8 -*-
"""填空题提交格式回归测试（issue #615）。"""
import os
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api.base import (  # noqa: E402
    Account,
    Chaoxing,
    StudyResult,
    build_work_submit_form,
    split_completion_answer,
)
from api.decode import _get_question_type  # noqa: E402


def make_question(
        answer="first\nsecond",
        *,
        question_id="42",
        type_code="2",
        q_type="completion",
        source="cover",
):
    return {
        "id": question_id,
        "title": "填空题",
        "options": "",
        "type": q_type,
        "answerField": {
            f"answer{question_id}": answer,
            f"answertype{question_id}": type_code,
        },
        f"answerSource{question_id}": source,
    }


def make_form(answer="first\nsecond", *, py_flag="", blank_count="2", **question_kwargs):
    question = make_question(answer, **question_kwargs)
    form = {"pyFlag": py_flag, "questions": [question]}
    if blank_count is not None:
        form[f"tiankongsize{question['id']}"] = blank_count
    return form


class CompletionTypeTests(unittest.TestCase):
    def test_old_and_new_completion_type_codes_are_both_completion(self):
        self.assertEqual(_get_question_type("2"), "completion")
        self.assertEqual(_get_question_type("10"), "completion")

    def test_other_question_types_are_unchanged(self):
        self.assertEqual(_get_question_type("0"), "single")
        self.assertEqual(_get_question_type("1"), "multiple")
        self.assertEqual(_get_question_type("3"), "judgement")
        self.assertEqual(_get_question_type("4"), "shortanswer")


class CompletionSplitTests(unittest.TestCase):
    def test_newlines_hashes_and_lists(self):
        self.assertEqual(split_completion_answer("first\nsecond"), ["first", "second"])
        self.assertEqual(
            split_completion_answer("first # second#third", expected_count=3),
            ["first", "second", "third"],
        )
        self.assertEqual(split_completion_answer(["first", "second"]), ["first", "second"])

    def test_single_blank_preserves_hash_characters(self):
        self.assertEqual(split_completion_answer("C# and foo#bar", expected_count=1),
                         ["C# and foo#bar"])

    def test_extra_delimiters_stay_in_last_blank(self):
        self.assertEqual(
            split_completion_answer("one#two#three", expected_count=2),
            ["one", "two#three"],
        )


class CompletionSubmitFormTests(unittest.TestCase):
    def test_double_blank_uses_editor_fields_and_declares_size(self):
        payload = build_work_submit_form(make_form())

        self.assertNotIn("questions", payload)
        self.assertNotIn("answer42", payload)
        self.assertEqual(payload["answerEditor421"], "first")
        self.assertEqual(payload["answerEditor422"], "second")
        self.assertEqual(payload["tiankongsize42"], 2)
        self.assertEqual(payload["answertype42"], "2")

    def test_single_blank_has_one_editor_field(self):
        payload = build_work_submit_form(
            make_form("C# and foo#bar", blank_count="1")
        )

        self.assertEqual(payload["answerEditor421"], "C# and foo#bar")
        self.assertNotIn("answerEditor422", payload)
        self.assertEqual(payload["tiankongsize42"], 1)

    def test_new_type_code_10_is_submitted_as_completion(self):
        payload = build_work_submit_form(
            make_form("one#two#three", type_code="10", blank_count="3")
        )

        self.assertEqual(payload["answerEditor421"], "one")
        self.assertEqual(payload["answerEditor422"], "two")
        self.assertEqual(payload["answerEditor423"], "three")
        self.assertEqual(payload["tiankongsize42"], 3)
        self.assertEqual(payload["answertype42"], "10")

    def test_save_mode_keeps_non_cover_answers_blank(self):
        payload = build_work_submit_form(
            make_form("guessed", py_flag="1", source="random", blank_count="2")
        )

        self.assertEqual(payload["answerEditor421"], "")
        self.assertEqual(payload["answerEditor422"], "")
        self.assertEqual(payload["tiankongsize42"], 2)

    def test_save_mode_keeps_cover_answer(self):
        payload = build_work_submit_form(make_form(py_flag="1", source="cover"))

        self.assertEqual(payload["answerEditor421"], "first")
        self.assertEqual(payload["answerEditor422"], "second")

    def test_other_question_types_keep_legacy_answer_field(self):
        payload = build_work_submit_form(
            make_form(
                "A",
                blank_count=None,
                question_id="7",
                type_code="0",
                q_type="single",
            )
        )

        self.assertEqual(payload["answer7"], "A")
        self.assertEqual(payload["answertype7"], "0")
        self.assertNotIn("answerEditor71", payload)
        self.assertNotIn("tiankongsize7", payload)


class FakeTiku:
    DISABLE = False
    COVER_RATE = 0
    is_manual = False

    def __init__(self, answers):
        self.name = "测试题库"
        self.answers = answers

    def query_all(self, questions, query_delay=0):
        return self.answers

    def get_submit_params(self):
        return ""


class StudyWorkSubmissionTests(unittest.TestCase):
    def run_work(self, answers, *, py_flag="", stu_status=4):
        questions = make_form("", py_flag=py_flag, blank_count="2")
        questions["questions"][0]["answerField"]["answer42"] = ""
        session = Mock()
        session.get.return_value = Mock(status_code=200, text="work page")
        submit = Mock(status_code=200)
        submit.json.return_value = {
            "status": True,
            "msg": "success!",
            "stuStatus": stu_status,
        }
        session.post.return_value = submit

        chaoxing = Chaoxing(Account("fixture", "fixture"), FakeTiku(answers))
        course = {"courseId": "1", "clazzId": "2"}
        job = {"jobid": "work-3", "enc": "enc"}
        job_info = {"knowledgeid": "4", "ktoken": "token", "cpi": "5"}

        with patch("api.base.SessionManager.get_session", return_value=session), \
                patch("api.base.decode_questions_info", return_value=questions):
            result = chaoxing.study_work(course, job, job_info)

        return result, session.post.call_args.kwargs["data"]

    def test_list_answer_is_split_into_editor_fields(self):
        result, payload = self.run_work([["first", "second"]])

        self.assertEqual(result, StudyResult.SUCCESS)
        self.assertNotIn("answer42", payload)
        self.assertEqual(payload["answerEditor421"], "first")
        self.assertEqual(payload["answerEditor422"], "second")
        self.assertEqual(payload["tiankongsize42"], 2)

    def test_success_with_stu_status_5_is_reported_as_error(self):
        result, payload = self.run_work([["first", "second"]], stu_status=5)

        self.assertEqual(result, StudyResult.ERROR)
        self.assertEqual(payload["answerEditor421"], "first")
        self.assertEqual(payload["answerEditor422"], "second")


if __name__ == "__main__":
    unittest.main()
