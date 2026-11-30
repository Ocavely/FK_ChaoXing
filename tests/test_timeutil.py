# -*- coding: utf-8 -*-
"""北京时间工具的回归测试。"""
import unittest
from datetime import datetime, timedelta, timezone

from api.timeutil import BEIJING, beijing_now, format_beijing, to_beijing


class BeijingTimeTests(unittest.TestCase):
    def test_beijing_is_fixed_utc_plus_eight(self):
        self.assertEqual(BEIJING.utcoffset(None), timedelta(hours=8))
        self.assertEqual(BEIJING.tzname(None), "Asia/Shanghai")

    def test_now_has_beijing_offset(self):
        self.assertEqual(beijing_now().utcoffset(), timedelta(hours=8))

    def test_utc_timestamp_is_converted_to_beijing(self):
        moment = to_beijing("2026-11-30T00:30:00+00:00")
        self.assertEqual(moment.isoformat(), "2026-11-30T08:30:00+08:00")
        self.assertEqual(
            format_beijing("2026-11-30T00:30:00+00:00"),
            "2026-11-30 08:30:00",
        )

    def test_naive_database_timestamp_is_treated_as_utc(self):
        self.assertEqual(
            format_beijing(datetime(2026, 11, 30, 0, 30)),
            "2026-11-30 08:30:00",
        )

    def test_empty_and_unparseable_values_use_fallback(self):
        self.assertEqual(format_beijing(None), "—")
        self.assertEqual(format_beijing("", fallback=None), None)
        self.assertEqual(format_beijing("从未登录"), "从未登录")


if __name__ == "__main__":
    unittest.main()
