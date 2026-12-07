import json
import unittest
from unittest.mock import Mock, patch

from api.base import Account, Chaoxing, StudyResult, match_multiple_answer
from api.decode import decode_questions_info


SINGLE = """
<div class="singleQuesId" data="41">
  <div class="TiMu" data="0"><div class="Zy_TItle">Which word matches?</div></div>
  <ul><li>A Alpha</li><li>B Beta</li></ul>
</div>
"""

READING_CHILD = """
<div class="readCompreHensionItem" name="fixture">
  <div class="clear"><i class="index">1</i><div class="clearfix">Sample question</div></div>
  <ul class="Zy_ulTop choice"><li>A Alpha</li><li>B Beta</li></ul>
</div>
"""


def reading_item(code, suffix, body="", stem="Example question"):
    return f"""
    <div class="readCompreHensionItem">
      <div class="clear"><i class="index">1</i><div class="clearfix">{stem}</div></div>
      <ul itemid="item-{suffix}" data="40-dom-{suffix}" qtype="{code}">{body}</ul>
    </div>
    """


def reading_form(*items):
    return f"""
    <form>
      {SINGLE}
      <div class="singleQuesId" data="40">
        <div class="TiMu" data="15">
          <div class="Zy_TItle"><p>First paragraph.</p><p>Second paragraph.</p></div>
          <input name="answer40">
          <input name="answertype40" value="15">
          <div class="readComprehensionQues" data="40">{''.join(items)}</div>
        </div>
      </div>
    </form>
    """


class GroupedQuestionTests(unittest.TestCase):
    def run_work(self, html, answer="Alpha", *, answers=None):
        tiku = Mock(DISABLE=False, COVER_RATE=0, is_manual=False, true_list=[], false_list=[])
        tiku.query_all.return_value = [answer] if answers is None else answers
        tiku.get_submit_params.return_value = ""
        session = Mock()
        session.get.return_value = Mock(status_code=200, text=html)
        session.post.return_value = Mock(status_code=200)
        session.post.return_value.json.return_value = {"status": True}
        with patch("api.base.SessionManager.get_session", return_value=session):
            result = Chaoxing(Account("fixture", "fixture"), tiku).study_work(
                {"courseId": "1", "clazzId": "2"},
                {"jobid": "work-3", "enc": "fixture"},
                {"knowledgeid": "4", "ktoken": "fixture", "cpi": "5"},
            )
        return result, tiku, session

    def test_group_without_own_title_does_not_take_child_type_or_options(self):
        html = f'<form><div class="singleQuesId" data="40">{SINGLE}</div></form>'
        parent, child = decode_questions_info(html)["questions"]
        self.assertEqual(parent, {"id": "40", "type": "grouped"})
        self.assertEqual(child["type"], "single")
        self.assertEqual(child["options"], "A Alpha\nB Beta")

    def test_group_with_passage_is_not_sent_to_ai_or_submitted(self):
        html = f"""
        <form><div class="singleQuesId" data="40">
          <div class="TiMu" data="99"><div class="Zy_TItle">Example passage</div></div>
          <div>{SINGLE}</div>
        </div></form>
        """
        result, tiku, session = self.run_work(html)
        self.assertEqual(result, StudyResult.ERROR)
        tiku.query_all.assert_not_called()
        session.post.assert_not_called()

    def test_unknown_or_missing_type_is_not_treated_as_short_answer(self):
        for html in (
            SINGLE.replace('data="0"', 'data="99"'),
            SINGLE.replace('class="TiMu"', 'class="placeholder"'),
        ):
            with self.subTest(html=html):
                result, tiku, session = self.run_work(f"<form>{html}</form>")
                self.assertEqual(result, StudyResult.ERROR)
                tiku.query_all.assert_not_called()
                session.post.assert_not_called()

    def test_reading_items_in_work_form_are_distinguished_from_plain_questions(self):
        html = f"""
        <form><div class="TiMu singleQuesId" data="40">
          <div class="Zy_TItle">Sample passage</div>
          {READING_CHILD}
        </div></form>
        """
        self.assertEqual(decode_questions_info(html)["questions"], [{"id": "40", "type": "reading_unsupported"}])
        result, tiku, session = self.run_work(html)
        self.assertEqual(result, StudyResult.ERROR)
        session.get.assert_called_once()
        tiku.query_all.assert_not_called()
        session.post.assert_not_called()

    def test_reading_review_with_inner_display_form_is_not_retried_or_submitted(self):
        html = f"""
        <div class="TiMu newTiMu singleQuesId" data="40">
          <div class="Zy_TItle">Sample passage</div>
          <form method="post">
            {READING_CHILD.replace("</ul>", '</ul><div class="myAnswerBx">Prior answer</div>')}
          </form>
        </div>
        """
        self.assertEqual(decode_questions_info(html), {"questions": [], "read_only_review": True})
        result, tiku, session = self.run_work(html)
        self.assertEqual(result, StudyResult.ERROR)
        session.get.assert_called_once()
        tiku.query_all.assert_not_called()
        session.post.assert_not_called()

    def test_supported_flat_question_is_still_answered(self):
        result, tiku, session = self.run_work(f"<form>{SINGLE}</form>")
        self.assertEqual(result, StudyResult.SUCCESS)
        tiku.query_all.assert_called_once()
        self.assertEqual(session.post.call_args.kwargs["data"]["answer41"], "A")

    def test_flat_multiple_choice_with_punctuated_option_text(self):
        multiple = SINGLE.replace('data="0"', 'data="1"').replace("A Alpha", "A Apples, pears")
        result, _, session = self.run_work(f"<form>{multiple}</form>", "Beta\nApples, pears")
        self.assertEqual(result, StudyResult.SUCCESS)
        self.assertEqual(session.post.call_args.kwargs["data"]["answer41"], "AB")

    def test_reading_children_receive_context_and_are_packed_under_parent(self):
        choices = "<li>A Apples, pears</li><li>B Banana</li><li>C Citrus fruit</li>"
        html = reading_form(
            reading_item("0", "a", choices, stem="Select one."),
            reading_item("1", "b", choices, stem="Select two."),
            reading_item("2", "c", '<li><input id="blankNum40-dom-c" value="2"></li>', stem="Fill both."),
            reading_item("3", "d", stem="Is it false?"),
            reading_item("4", "e", stem="Explain."),
        )
        result, tiku, session = self.run_work(
            html,
            answers=["Alpha", "Apples, pears", "CA", "first\nsecond", "false", "a < b"],
        )
        self.assertEqual(result, StudyResult.SUCCESS)
        queried = tiku.query_all.call_args.args[0]
        self.assertEqual([q["type"] for q in queried], [
            "single", "single", "multiple", "completion", "judgement", "shortanswer",
        ])
        for child in queried[1:]:
            self.assertIn("First paragraph. Second paragraph.", child["title"])
        self.assertIn("Select two.", queried[2]["title"])
        payload = session.post.call_args.kwargs["data"]
        self.assertEqual(payload["answerwqbid"], "41,40,")
        self.assertEqual(payload["answertype40"], "15")
        self.assertEqual(payload["answer41"], "A")
        self.assertFalse(any("dom" in key for key in payload))
        self.assertEqual(json.loads(payload["answer40"]), [{
            "item-a": {"type": 0, "answer": "A"},
            "item-b": {"type": 1, "answer": "AC"},
            "item-c": {"type": 2, "answer": [
                {"content": "<p>first</p>", "name": "1"},
                {"content": "<p>second</p>", "name": "2"},
            ]},
            "item-d": {"type": 3, "answer": False},
            "item-e": {"type": 4, "answer": "<p>a &lt; b</p>"},
        }])

    def test_missing_reading_child_forces_save_only(self):
        html = reading_form(
            reading_item("0", "a", "<li>A Apples</li><li>B Bananas</li>"),
            reading_item("2", "b", '<li><input id="blankNum40-dom-b" value="2"></li>'),
        )
        result, _, session = self.run_work(html, answers=["Alpha", "Apples", "only one"])
        self.assertEqual(result, StudyResult.ERROR)
        payload = session.post.call_args.kwargs["data"]
        self.assertEqual(payload["pyFlag"], "1")
        group = json.loads(payload["answer40"])[0]
        self.assertEqual(group["item-a"]["answer"], "A")
        self.assertEqual(group["item-b"]["answer"], [
            {"content": "", "name": "1"}, {"content": "", "name": "2"},
        ])

    def test_unsupported_reading_child_stops_before_query(self):
        result, tiku, session = self.run_work(reading_form(reading_item("99", "a")))
        self.assertEqual(result, StudyResult.ERROR)
        tiku.query_all.assert_not_called()
        session.post.assert_not_called()

    def test_page_without_form_returns_no_questions(self):
        self.assertEqual(decode_questions_info("<p>No quiz</p>")["questions"], [])


class MultipleAnswerTests(unittest.TestCase):
    OPTIONS = "A. Apples, pears\nB. Banana\nC. Citrus fruit\nD. Grapes"

    def test_compact_and_delimited_labels_are_sorted_and_deduplicated(self):
        for answer in ("CA", "C, A", "C\nA\nC"):
            with self.subTest(answer=answer):
                self.assertEqual(match_multiple_answer(answer, self.OPTIONS), "AC")

    def test_full_option_lines_keep_spaces_and_punctuation(self):
        self.assertEqual(match_multiple_answer("Citrus fruit\nApples, pears", self.OPTIONS), "AC")

    def test_incomplete_match_is_not_counted_as_covered(self):
        self.assertEqual(match_multiple_answer("Banana\nunmatched", self.OPTIONS), "")
        self.assertEqual(match_multiple_answer("A, Z", self.OPTIONS), "")

    def test_ambiguous_option_text_is_not_assigned_to_the_first_label(self):
        self.assertEqual(match_multiple_answer("Same", "A. Same\nB. Same"), "")
