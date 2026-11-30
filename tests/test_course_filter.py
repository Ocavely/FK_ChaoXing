import unittest

from api.exceptions import InputFormatError
from main import filter_courses


class CourseFilterTests(unittest.TestCase):
    def setUp(self):
        self.courses = [
            {"courseId": "123", "clazzId": "1", "title": "课程一"},
            {"courseId": "456", "clazzId": "2", "title": "课程二"},
        ]

    def test_unmatched_course_id_fails_instead_of_running_every_course(self):
        with self.assertRaisesRegex(InputFormatError, "未匹配任何课程"):
            filter_courses(self.courses, ["999"])

    def test_all_keyword_explicitly_selects_every_course(self):
        self.assertEqual(filter_courses(self.courses, ["all"]), self.courses)

    def test_matching_course_id_keeps_matching_classes(self):
        self.assertEqual(filter_courses(self.courses, ["456"]), [self.courses[1]])


if __name__ == "__main__":
    unittest.main()
