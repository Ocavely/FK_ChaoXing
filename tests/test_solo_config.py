import configparser
import tempfile
import unittest
from pathlib import Path

import solo_config
from solo_ai import TIKU_DEFAULTS


class SoloConfigTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="solo config ")
        self.path = Path(self.temp.name) / "config.ini"

    def tearDown(self):
        self.temp.cleanup()

    def values(self, **changes):
        values = solo_config.to_flat({
            section: dict(defaults)
            for section, defaults in solo_config.DEFAULTS.items()
        })
        values.update(changes)
        return values

    def test_missing_file_loads_desktop_defaults(self):
        config = solo_config.load(self.path)
        self.assertEqual(config["common"]["jobs"], "1")
        self.assertEqual(config["common"]["speed"], "1")
        self.assertEqual(config["common"]["retry_interval"], "1")
        self.assertEqual(config["common"]["target_count"], "100")
        self.assertEqual(config["common"]["force_video_time"], "false")
        self.assertEqual(config["notification"]["provider"], "")
        self.assertEqual(config["tiku"]["provider"], "")

    def test_save_writes_only_known_fields_and_prunes_legacy(self):
        self.path.write_text(
            "[common]\nusername=fixture\nlegacy_key=drop\nuser_agent=fixture-ua\n"
            "[tiku]\nprovider=TikuGo,TikuYanxi\ntokens=fixture-token\n"
            "true_list=自定义\nfuture_setting=drop\n"
            "[schedule]\nenabled=true\n"
            "[notification]\nprovider=Bark\nurl=https://example.test/push\n"
            "tg_chat_id=\n",
            encoding="utf-8",
        )
        config = solo_config.load(self.path)
        solo_config.save(self.path, solo_config.to_flat(config))
        parser = configparser.ConfigParser(interpolation=None)
        parser.read(self.path, encoding="utf-8")
        self.assertNotIn("legacy_key", parser["common"])
        self.assertNotIn("future_setting", parser["tiku"])
        self.assertFalse(parser.has_section("schedule"))
        self.assertEqual(parser["common"]["user_agent"], "fixture-ua")
        self.assertEqual(parser["tiku"]["provider"], "TikuGo,TikuYanxi")
        self.assertEqual(parser["tiku"]["tokens"], "fixture-token")
        self.assertEqual(parser["tiku"]["true_list"], "自定义")
        self.assertEqual(parser["notification"]["provider"], "Bark")
        self.assertEqual(parser["notification"]["url"], "https://example.test/push")

    def test_unused_notification_section_is_not_written(self):
        solo_config.save(self.path, self.values())
        text = self.path.read_text(encoding="utf-8")
        self.assertNotIn("[notification]", text)
        self.assertNotIn("[schedule]", text)
        self.assertIn("[common]", text)
        self.assertIn("[tiku]", text)

    def test_notification_roundtrip_and_telegram_requires_chat_id(self):
        values = self.values(
            notify_provider="Telegram",
            notify_url="https://api.telegram.test/bot/sendMessage",
            notify_tg_chat_id="",
        )
        with self.assertRaises(ValueError):
            solo_config.save(self.path, values)
        values["notify_tg_chat_id"] = "42"
        solo_config.save(self.path, values)
        config = solo_config.load(self.path)
        self.assertEqual(config["notification"]["provider"], "Telegram")
        self.assertEqual(config["notification"]["tg_chat_id"], "42")

    def test_notification_url_must_be_http(self):
        for url in ("ftp://example.test", "example.test/push", "https://user:pw@example.test"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                solo_config.save(
                    self.path,
                    self.values(notify_provider="Bark", notify_url=url),
                )

    def test_numeric_and_choice_validation(self):
        for changes in (
            {"jobs": "0"},
            {"jobs": "17"},
            {"jobs": "x"},
            {"speed": "0.9"},
            {"speed": "2.1"},
            {"speed": "nan"},
            {"retry_interval": "-1"},
            {"retry_interval": "nan"},
            {"target_count": "0"},
            {"video_mode": "other"},
            {"notopen_action": "ask"},
        ):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                solo_config.save(self.path, self.values(**changes))

    def test_user_agent_line_break_is_rejected(self):
        with self.assertRaises(ValueError):
            solo_config.save(self.path, self.values(user_agent="a\r\nb"))

    def test_ai_provider_still_validates_connection_fields(self):
        values = self.values(provider="AI")
        with self.assertRaises(ValueError):
            solo_config.save(self.path, values)
        values.update(endpoint="https://example.test/v1", key="k", model="m")
        solo_config.save(self.path, values)
        _, tiku, _ = __import__("main").load_config_from_file(self.path)
        self.assertEqual(tiku["provider"], "AI")
        self.assertEqual(tiku["model"], "m")

    def test_third_party_provider_is_preserved(self):
        solo_config.save(
            self.path,
            self.values(
                provider="TikuGo,TikuYanxi",
                tokens="fixture-token",
            ),
        )
        config = solo_config.load(self.path)
        self.assertEqual(config["tiku"]["provider"], "TikuGo,TikuYanxi")
        self.assertEqual(config["tiku"]["tokens"], "fixture-token")

    def test_flat_mapping_keeps_notification_separate_from_tiku(self):
        values = self.values(provider="AI", notify_provider="Bark")
        config = solo_config.from_flat(values)
        self.assertEqual(config["tiku"]["provider"], "AI")
        self.assertEqual(config["notification"]["provider"], "Bark")
        self.assertIn("provider", solo_config.to_flat(config))
        self.assertIn("notify_provider", solo_config.to_flat(config))

    def test_template_matches_known_schema_and_has_no_schedule(self):
        root = Path(__file__).resolve().parents[1]
        config = solo_config.load(root / "solo_config_template.ini")
        text = (root / "solo_config_template.ini").read_text(encoding="utf-8")
        self.assertNotIn("[schedule]", text)
        self.assertEqual(set(config["common"]), set(solo_config.COMMON_DEFAULTS))
        self.assertEqual(set(config["tiku"]), set(TIKU_DEFAULTS))
        self.assertEqual(set(config["notification"]), set(solo_config.NOTIFICATION_DEFAULTS))


if __name__ == "__main__":
    unittest.main()
