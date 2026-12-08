import math
import tempfile
import unittest
from datetime import date,timedelta
from pathlib import Path
from recovery_health_dashboard.analytics import cycle_analysis,daily_series,monthly,rolling
from recovery_health_dashboard.wellness import daily_row,sleep_row,activity_row,sync_history
from recovery_health_dashboard.storage import load

class TestHistory(unittest.TestCase):
    def test_official_nested_metric_fields(self):
        r=daily_row({"calendarDate":"2026-01-02","heartRate":{"restingValue":51},"movement":{"steps":{"value":5000}},"stress":{"avgLevel":20},"bodyBattery":{"maxValue":88,"minValue":15},"respiration":{"avgValue":14}})
        self.assertEqual([r[k] for k in ("resting_hr","steps","stress_avg","battery_max","battery_min","respiration_avg")],[51,5000,20,88,15,14])
        self.assertIsNone(daily_row({"calendarDate":"2026-01-02"})["resting_hr"])
        self.assertEqual(sleep_row({"calendarDate":"2026-01-02","sleepTimeSeconds":28800,"sleepScores":{"overall":{"value":91}}})["sleep_hours"],8)
        k,r=activity_row({"activityId":234,"startTimeLocal":"2026-01-02 10:00:00","duration":3600,"activityTrainingLoad":123,"activityName":"PRIVATE"})
        self.assertEqual(r["load"],123);self.assertNotIn("activityName",r);self.assertEqual(len(k),64)
    def test_coverage_and_no_double_count(self):
        g={"hrv":{},"wellness":{"2026-01-01":{"resting_hr":50},"2026-01-10":{"resting_hr":51}},
           "activity_history_ranges":[["2026-01-01","2026-01-10"]],
           "activity_history":{"a":{"date":"2026-01-02","load":100},"b":{"date":"2026-01-09","load":None}}}
        rows=daily_series(g,fit_activities=[{"date":"2026-01-02","training_load_peak":100}])
        self.assertEqual(rows[1]["load"],100);self.assertEqual(rows[6]["load_7"],100);self.assertIsNone(rows[8]["load_7"])
        self.assertEqual(rows[0]["load"],0);self.assertIsNone(rows[8]["load"])
        self.assertIsNone(rows[6]["resting_hr_7"])
    def test_cycle_with_gaps_and_trend(self):
        start=date(2023,1,2)
        rows=[{"date":(start+timedelta(days=i)).isoformat(),"overnight_ms":None if i//7%11==5 else 50+.012*i+8*math.sin(2*math.pi*i/84)} for i in range(750)]
        c=cycle_analysis(rows)
        self.assertLessEqual(abs(c["peaks"][0]["period"]-84),1)
        self.assertGreater(c["peaks"][0]["score"],.95)
        self.assertFalse(cycle_analysis(rows[:55])["scan"])
        self.assertFalse(cycle_analysis([dict(r,overnight_ms=50) for r in rows])["scan"])
        self.assertLessEqual(max(p["period"] for p in c["scan"]),c["span_days"]/3)
    def test_sync_mock(self):
        class Client:
            def hrv(self,lo,hi):return {"hrvSummaries":[{"calendarDate":lo,"lastNightAvg":62}]}
            def get(self,path,p):
                r={"calendarDate":p["startDate"]}
                if "sleep-service" in path:return [dict(r,sleepTimeSeconds=27000)]
                return {"data":[dict(r,heartRate={"restingValue":52})]}
            def activities(self,offset,lo,hi):return [{"activityId":int(lo.replace("-","")),"startTimeLocal":lo+" 08:00:00","activityTrainingLoad":42}]
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"test.json";start=date(2026,1,1);end=date(2026,1,30)
            sync_history(Client(),start,end,db)
            sync_history(Client(),start,end,db)
            g=load(db)
            self.assertEqual(g["activity_history_ranges"],[["2026-01-01","2026-01-30"]])
            self.assertEqual(g["wellness"]["2026-01-01"]["resting_hr"],52)
            self.assertEqual(g["wellness"]["2026-01-01"]["sleep_hours"],7.5)
            self.assertEqual(g["hrv"]["2026-01-01"]["overnight_ms"],62)
            self.assertEqual(len(g["activity_history"]),2)
