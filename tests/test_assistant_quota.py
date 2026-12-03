import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from assistant_quota import (  # noqa: E402
    FREE_DAILY_LIMIT,
    FREE_LIFETIME_LIMIT,
    PREMIUM_DAILY_LIMIT,
    can_charge_free_user,
    quota_payload,
)


class AssistantQuotaTest(unittest.TestCase):
    def test_free_starter_remaining(self):
        payload = quota_payload(False, False, 5, 0)
        self.assertEqual(payload["remaining"], 10)
        self.assertEqual(payload["mode"], "lifetime")

    def test_free_daily_after_starter(self):
        payload = quota_payload(False, False, 15, 1)
        self.assertEqual(payload["mode"], "free_daily")
        self.assertEqual(payload["remaining"], 1)

    def test_free_daily_exhausted(self):
        payload = quota_payload(False, False, 15, 2)
        self.assertTrue(payload["exhausted"])
        self.assertEqual(payload["remaining"], 0)

    def test_premium_daily(self):
        payload = quota_payload(True, True, 3, 4)
        self.assertEqual(payload["remaining"], 6)
        self.assertEqual(payload["mode"], "daily")

    def test_can_charge_starter(self):
        self.assertTrue(can_charge_free_user(10, 0))

    def test_can_charge_daily_cap(self):
        self.assertFalse(can_charge_free_user(15, FREE_DAILY_LIMIT))


if __name__ == "__main__":
    unittest.main()