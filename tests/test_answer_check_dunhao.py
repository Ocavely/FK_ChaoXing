import unittest

from api.answer_check import check_single


class SingleAnswerDelimiterTests(unittest.TestCase):
    def test_dunhao_inside_answer_text_is_not_multiple_choice(self):
        self.assertTrue(check_single("坚持独立负责、不参与国际组织的活动"))
        self.assertTrue(check_single("点面结合、标本兼治"))

    def test_clear_multiple_answer_delimiters_are_still_rejected(self):
        self.assertFalse(check_single("答案一\n答案二"))
        self.assertFalse(check_single("答案一|答案二"))


if __name__ == "__main__":
    unittest.main()
