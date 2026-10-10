import importlib.machinery
import importlib.util
import os
import sys
import time
import unittest
from pathlib import Path

sys.dont_write_bytecode = True


def load_whoop():
    """Import the extensionless `whoop` script as a module."""
    path = Path(__file__).resolve().parent.parent / "whoop"
    loader = importlib.machinery.SourceFileLoader("whoop", str(path))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader("whoop", loader))
    loader.exec_module(module)
    return module


whoop = load_whoop()


class IsoDateTest(unittest.TestCase):
    def setUp(self):
        self.old_tz = os.environ.get("TZ")
        os.environ["TZ"] = "America/New_York"
        time.tzset()

    def tearDown(self):
        if self.old_tz is None:
            os.environ.pop("TZ", None)
        else:
            os.environ["TZ"] = self.old_tz
        time.tzset()

    def test_bare_date_is_local_midnight(self):
        self.assertEqual(whoop.iso_date("2026-10-10"), "2026-10-10T04:00:00.000Z")  # EDT
        self.assertEqual(whoop.iso_date("2026-01-15"), "2026-01-15T05:00:00.000Z")  # EST

    def test_full_timestamp_passes_through(self):
        self.assertEqual(whoop.iso_date("2026-10-01T12:00:00.000Z"), "2026-10-01T12:00:00.000Z")


if __name__ == "__main__":
    unittest.main()
