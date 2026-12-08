import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from recovery_health_dashboard.review import check_repo, make_snapshot, main

class ReviewTests(unittest.TestCase):
    def test_private_owner_required(self):
        valid={"nameWithOwner":"Example/health","visibility":"PRIVATE","isFork":False,
               "viewerPermission":"ADMIN","url":"https://github.com/Example/health"}
        for changes in ({}, {"visibility":"PUBLIC"}, {"visibility":"INTERNAL"},
                        {"isFork":True}, {"viewerPermission":"WRITE"},
                        {"nameWithOwner":"Other/health"}, {"url":"https://other.example/Example/health"}):
            with patch("recovery_health_dashboard.review.run",side_effect=["Example\n",json.dumps(dict(valid,**changes))]):
                if changes:
                    with self.assertRaises(ValueError):
                        check_repo("Example/health")
                else:
                    self.assertEqual(check_repo("Example/health"),"Example/health")

    def test_snapshot_sanitizes_and_preserves_notes(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); db=root/"garmin.json"; dst=root/"repo"
            dst.mkdir(); (dst/"observations.md").write_text("Synthetic note")
            db.write_text(json.dumps({"schema":1,"hrv":{"2025-01-01":{"date":"2025-01-01","overnight_ms":50,"private":"SECRET"}},
                "wellness":{"2025-01-01":{"date":"2025-01-01","resting_hr":55,"name":"SECRET"}},
                "activities":{"raw":{"secret":"SECRET"}},"token":"SECRET"}))
            make_snapshot(db,dst)
            make_snapshot(db,dst)
            self.assertEqual((dst/"observations.md").read_text(),"Synthetic note")
            for f in (dst/"latest").iterdir():
                self.assertNotIn("SECRET",f.read_text())
            self.assertTrue((dst/"latest/wellness-daily-2025.csv").exists())
            self.assertIn("50.00 (1/7)",(dst/"latest/START_HERE.md").read_text())

    def test_confirmation_decline_never_clones(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); (root/"data").mkdir(); (root/"data/garmin.json").write_text("{}")
            with patch("recovery_health_dashboard.review.check_repo",return_value="Example/health"), \
                 patch("builtins.input",return_value="no"), \
                 patch("recovery_health_dashboard.review.run") as run:
                self.assertEqual(main(["--home",td,"--repository","Example/health"]),0)
                run.assert_not_called()

if __name__=="__main__":
    unittest.main()
