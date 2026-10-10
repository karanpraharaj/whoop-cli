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


WORKOUT = {
    "start": "2026-10-10T03:12:00.810Z",
    "end": "2026-10-10T03:27:00.810Z",
    "timezone_offset": "-05:00",
    "sport_name": "walking",
    "score": {
        "strain": 4.7,
        "kilojoule": 418.4,
        "average_heart_rate": 115,
        "max_heart_rate": 163,
        "zone_durations": {"zone_one_milli": 300000, "zone_two_milli": 600000},
    },
}


def sleep_record(nap=False, scored=True):
    hour = 3_600_000
    record = {
        "start": "2026-10-04T23:26:00.000Z",
        "end": "2026-10-05T00:26:00.000Z",
        "created_at": "2026-10-05T00:30:00.000Z",
        "timezone_offset": "-05:00",
        "nap": nap,
        "score_state": "SCORED" if scored else "PENDING_SCORE",
    }
    if scored:
        record["score"] = {
            "sleep_efficiency_percentage": 90.0,
            "sleep_performance_percentage": 80.0,
            "sleep_consistency_percentage": 70.0,
            "stage_summary": {"total_in_bed_time_milli": hour, "total_light_sleep_time_milli": hour},
            "sleep_needed": {
                "baseline_milli": 8 * hour,
                "need_from_sleep_debt_milli": 2 * hour,
                "need_from_recent_strain_milli": hour,
                "need_from_recent_nap_milli": -hour,
            },
        }
    return record


class FormatTest(unittest.TestCase):
    def test_workout_shows_zones_kcal_and_local_time(self):
        out = whoop.format_workouts({"records": [WORKOUT]}, detailed=True)
        self.assertIn("2026-10-09 22:12: Walking", out)
        self.assertIn("100 kcal", out)
        self.assertIn("Zone 1 (light): 5min", out)
        self.assertIn("Zone 2 (moderate): 10min", out)

    def test_sleep_labels_naps_and_uses_local_date(self):
        out = whoop.format_sleep({"records": [sleep_record(nap=True)]})
        self.assertTrue(out.startswith("2026-10-04: 1.0h nap"), out)

    def test_sleep_need_includes_strain_and_nap(self):
        out = whoop.format_sleep({"records": [sleep_record()]}, detailed=True)
        self.assertIn("Sleep Needed: 10.0h", out)

    def test_unscored_sleep_does_not_crash(self):
        out = whoop.format_sleep({"records": [sleep_record(scored=False)]})
        self.assertIn("not scored yet", out)

    def test_strain_shows_kcal_and_wake_day(self):
        # Cycles start at sleep onset: 10 pm Oct 9 is the Oct 10 day, 1 am Oct 3 is the Oct 3 day
        score = {"strain": 5.0, "kilojoule": 4184.0, "average_heart_rate": 70, "max_heart_rate": 150}
        evening = {"start": "2026-10-10T03:00:00.000Z", "timezone_offset": "-05:00", "score": score}
        after_midnight = {"start": "2026-10-03T06:04:00.000Z", "timezone_offset": "-05:00", "score": score}
        out = whoop.format_strain({"records": [evening, after_midnight]}).splitlines()
        self.assertTrue(out[0].startswith("2026-10-10: Strain 5.0 | 1000 kcal"), out)
        self.assertTrue(out[1].startswith("2026-10-03:"), out)


class FetchRecordsTest(unittest.TestCase):
    def test_follows_next_token_until_limit(self):
        pages = {None: {"records": list(range(25)), "next_token": "a"},
                 "a": {"records": list(range(25, 50)), "next_token": "b"}}
        calls = []

        def fake_request(config, token, endpoint, params=None):
            calls.append(dict(params))
            return pages[params.get("nextToken")]

        original = whoop.api_request
        whoop.api_request = fake_request
        try:
            data = whoop.fetch_records({}, {}, "/v2/recovery", {}, limit=30)
        finally:
            whoop.api_request = original

        self.assertEqual(data["records"], list(range(30)))
        self.assertEqual([c["limit"] for c in calls], [25, 5])
        self.assertEqual(calls[1]["nextToken"], "a")


class Response:
    def __init__(self, status, body=None, headers=None):
        self.status_code, self.body, self.headers, self.text = status, body, headers or {}, ""

    def json(self):
        return self.body


class Patch:
    """Temporarily replace attributes on the whoop module (or objects it holds)."""

    def __init__(self, **attrs):
        self.attrs = attrs

    def __enter__(self):
        self.saved = {}
        for dotted, value in self.attrs.items():
            target, name = self._resolve(dotted)
            self.saved[dotted] = getattr(target, name)
            setattr(target, name, value)
        return self

    def __exit__(self, *exc):
        for dotted, value in self.saved.items():
            target, name = self._resolve(dotted)
            setattr(target, name, value)

    @staticmethod
    def _resolve(dotted):
        parts = dotted.split("__")
        target = whoop
        for part in parts[:-1]:
            target = getattr(target, part)
        return target, parts[-1]


class ReliabilityTest(unittest.TestCase):
    def test_today_lists_every_workout(self):
        calls = {}

        def fake_request(config, token, endpoint, params=None):
            calls[endpoint] = dict(params)
            return None

        with Patch(get_token=lambda config: {}, api_request=fake_request), \
                open(os.devnull, "w") as devnull, Patch(sys__stdout=devnull):
            whoop.cmd_today(None, {})
        self.assertEqual(calls["/v2/activity/workout"]["limit"], 25)

    def test_rate_limited_request_waits_and_retries(self):
        responses = [Response(429, headers={"X-RateLimit-Reset": "3"}), Response(200, {"records": []})]
        sleeps = []
        with Patch(requests__get=lambda *a, **k: responses.pop(0), time__sleep=sleeps.append), \
                open(os.devnull, "w") as devnull, Patch(sys__stderr=devnull):
            data = whoop.api_request({"api_base": ""}, {"access_token": "x"}, "/v2/cycle")
        self.assertEqual(data, {"records": []})
        self.assertEqual(sleeps, [3])

    def test_login_fails_fast_without_a_terminal(self):
        opened = []
        with Patch(sys__stdin=open(os.devnull)), Patch(webbrowser__open=opened.append), \
                open(os.devnull, "w") as devnull, Patch(sys__stderr=devnull):
            with self.assertRaises(SystemExit):
                whoop.authenticate({})
        self.assertEqual(opened, [])

    def test_rejected_token_reuses_one_another_process_saved(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            token_file, lock_file = Path(tmp) / "token.json", Path(tmp) / ".token.lock"
            token_file.write_text('{"access_token": "fresh", "refresh_token": "r2"}')

            def no_refresh(config, token):
                raise AssertionError("must not spend a refresh token another process already rotated")

            with Patch(TOKEN_FILE=token_file, LOCK_FILE=lock_file, refresh_token=no_refresh):
                token = whoop.recover_token({}, {"access_token": "stale", "refresh_token": "r1"})
        self.assertEqual(token["access_token"], "fresh")


if __name__ == "__main__":
    unittest.main()
