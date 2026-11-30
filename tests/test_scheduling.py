import unittest
from webapp.scheduler import parse_windows


class ScheduleWindowTests(unittest.TestCase):
    def test_parses_multiple_daily_windows(self):
        self.assertEqual(
            parse_windows("14:00-15:00\n17:00-17:30"),
            [["14:00", "15:00"], ["17:00", "17:30"]],
        )

    def test_rejects_invalid_or_overnight_windows(self):
        for value in ("25:00-26:00", "17:30-17:00", "09:00", "14:00-15:00\n14:30-15:30"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse_windows(value)

    def test_adjacent_windows_are_allowed(self):
        self.assertEqual(
            parse_windows("14:00-15:00\n15:00-15:30"),
            [["14:00", "15:00"], ["15:00", "15:30"]],
        )

    def test_empty_schedule_disables_scheduling(self):
        self.assertEqual(parse_windows(" \n "), [])

if __name__ == "__main__":
    unittest.main()
