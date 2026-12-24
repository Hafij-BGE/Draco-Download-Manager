"""What's new: release list, update detection and NEW tags. Run: python3 -m unittest discover tests"""

import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

from draco import __version__, config, native, whatsnew
from draco.config import Settings

DAY = 24 * 3600


class ReleaseListTest(unittest.TestCase):
    def test_installed_version_comes_first_with_three_before_it(self):
        shown = whatsnew.releases()
        self.assertEqual(shown[0]["version"], __version__)
        self.assertEqual(len(shown), 4)
        dates = [date.fromisoformat(r["date"]) for r in shown]
        self.assertEqual(dates, sorted(dates, reverse=True))

    def test_every_change_has_a_known_label_and_text(self):
        for r in whatsnew.releases():
            self.assertTrue(r["changes"], r["version"])
            for kind, text in r["changes"]:
                self.assertIn(kind, whatsnew.LABELS)
                self.assertTrue(text.strip())

    def test_an_older_version_does_not_list_newer_ones(self):
        self.assertEqual(whatsnew.releases("1.9.2")[0]["version"], "1.9.2")


class WhenToShowTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        self.s = Settings(self.dir / "settings.json")

    def test_brand_new_install_stays_quiet_and_stores_its_version(self):
        self.assertFalse(whatsnew.is_pending(self.s, used_before=False))
        self.assertEqual(Settings(self.s.path)["last_seen_version"], __version__)
        self.assertFalse(whatsnew.is_pending(Settings(self.s.path), used_before=True))

    def test_update_from_a_version_that_stored_nothing_shows_once(self):
        self.assertTrue(whatsnew.is_pending(self.s, used_before=True))
        self.assertTrue(whatsnew.is_pending(self.s, used_before=True))     # hidden start: still waiting
        whatsnew.mark_seen(self.s)
        self.assertFalse(whatsnew.is_pending(Settings(self.s.path), used_before=True))

    def test_later_update_shows_again(self):
        whatsnew.mark_seen(self.s, "1.10.0")
        self.assertTrue(whatsnew.is_pending(self.s, used_before=True, version="1.11.0"))

    def test_earlier_settings_downloads_or_browser_host_count_as_used(self):
        files = [self.dir / n for n in ("s.json", "downloads.json", "host.py")]
        with mock.patch.object(config, "SETTINGS_FILE", files[0]), \
                mock.patch.object(config, "DOWNLOADS_FILE", files[1]), \
                mock.patch.object(native, "host_script_path", lambda: files[2]):
            self.assertFalse(whatsnew.was_used_before())
            for f in files:
                f.write_text("{}")
                self.assertTrue(whatsnew.was_used_before(), f.name)
                f.unlink()

    def test_new_tags_last_three_days(self):
        self.assertFalse(whatsnew.show_new_tags(self.s))
        whatsnew.mark_seen(self.s, now=1000)
        self.assertTrue(whatsnew.show_new_tags(self.s, now=1000 + 3 * DAY - 1))
        self.assertFalse(whatsnew.show_new_tags(self.s, now=1000 + 3 * DAY))


if __name__ == "__main__":
    unittest.main()
