import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from streak import (  # noqa: E402
    badges_for_entry_saved,
    normalize_streak_meta,
    update_streak_for_activity,
)


class StreakTest(unittest.TestCase):
    def test_first_day_streak(self):
        meta, badges = update_streak_for_activity({}, "2026-12-03")
        self.assertEqual(meta["current_streak"], 1)
        self.assertEqual(meta["last_active_date"], "2026-12-03")
        self.assertEqual(badges, [])

    def test_consecutive_days(self):
        meta, _ = update_streak_for_activity(
            {"streak": {"current_streak": 2, "best_streak": 2, "last_active_date": "2026-12-02"}},
            "2026-12-03",
        )
        self.assertEqual(meta["current_streak"], 3)
        self.assertIn("streak_3", meta["badges"])

    def test_belief_drop_badge(self):
        meta, new = badges_for_entry_saved(
            normalize_streak_meta({}),
            entry_count=1,
            before=80,
            after=45,
        )
        self.assertIn("first_entry", new)
        self.assertIn("belief_drop_30", new)


if __name__ == "__main__":
    unittest.main()