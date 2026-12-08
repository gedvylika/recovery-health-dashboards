import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from recovery_health_dashboard.analytics import daily_series
from recovery_health_dashboard.cli import main
from recovery_health_dashboard.client import read_key
from recovery_health_dashboard.report import build, build_payload, write_reports

class StandaloneTests(unittest.TestCase):
    def test_empty_profile_build(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            with patch("recovery_health_dashboard.cli.GarminClient") as client:
                self.assertEqual(main(["--home",folder,"build"]),0)
                client.assert_not_called()
            self.assertTrue((root/"report/index.html").exists())
            self.assertTrue((root/"report/hrv.html").exists())
            self.assertFalse((root/"garmin-key").exists())
    def test_environment_key_isolated(self):
        with tempfile.TemporaryDirectory() as folder:
            key=Path(folder)/"garmin-key"
            with patch.dict(os.environ,{"GARMIN_PERSONAL_API_KEY":"other-profile"}):
                with patch("getpass.getpass",return_value="synthetic-key"):
                    self.assertEqual(read_key(key,allow_env=False),"synthetic-key")
                self.assertFalse(key.exists())
                with patch("getpass.getpass",return_value="synthetic-key"):
                    self.assertEqual(read_key(key,True,allow_env=False),"synthetic-key")
                self.assertEqual(read_key(key,allow_env=False),"synthetic-key")
    def test_covered_empty_activity_range(self):
        rows=daily_series({"activity_history_ranges":[["2025-01-01","2025-01-08"]]})
        self.assertEqual(len(rows),8)
        self.assertEqual(rows[-1]["activity_duration_7"],0)
        self.assertEqual(rows[-1]["load_7"],0)
        self.assertIsNone(rows[-1]["overnight_ms_7"])
    def test_extension_and_offline_reports(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            rows=daily_series({"hrv":{"2025-01-01":{"overnight_ms":45}}})
            rows[0]["example_metric"]=42
            write_reports(build_payload(rows),root,extra_panels=[("demo","Example","Synthetic","x",[("example_metric","Example")])])
            html=(root/"index.html").read_text()
            self.assertIn('"example_metric":42',html)
            self.assertIn('"extra_panels":[["demo"',html)
            self.assertNotIn("<script src=",html)
            self.assertNotIn("kettlebell",html.lower())
            self.assertTrue((root/"wellness-daily.csv").exists())
