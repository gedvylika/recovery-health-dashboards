"""Allowlisted Garmin wellness and historical activity summaries."""
import hashlib
import math
from datetime import date, timedelta

DAILY = "/usersummary-service/v2/dailysummaries"
SLEEP = "/sleep-service/sleep/dailySleepSummariesByDate"

def number(x, low=0, high=float("inf")):
    return x if type(x) in (int,float) and math.isfinite(x) and low <= x <= high else None

def field(row, *paths, low=0, high=float("inf")):
    for path in paths:
        x = row
        for key in path.split("."):
            x = x.get(key) if isinstance(x,dict) else None
        x = number(x,low,high)
        if x is not None: return x
    return None

def day_of(row):
    return date.fromisoformat(row["calendarDate"]).isoformat()

def daily_row(r):
    return {"date":day_of(r),
        "resting_hr":field(r,"heartRate.restingValue","heartRate.restingHeartRate","restingHeartRate",low=25,high=220),
        "steps":field(r,"movement.steps.value","movement.totalSteps","movement.steps","totalSteps"),
        "stress_avg":field(r,"stress.avgLevel","stress.averageStressLevel","stress.avgStressLevel","averageStressLevel",high=100),
        "battery_max":field(r,"bodyBattery.maxValue","bodyBattery.bodyBatteryHighestValue","bodyBattery.highestValue","bodyBattery.highestBodyBattery","bodyBattery.maxBodyBattery",high=100),
        "battery_min":field(r,"bodyBattery.minValue","bodyBattery.bodyBatteryLowestValue","bodyBattery.lowestValue","bodyBattery.lowestBodyBattery","bodyBattery.minBodyBattery",high=100),
        "respiration_avg":field(r,"respiration.avgValue","respiration.avgWakingRespirationValue","respiration.averageRespirationValue",low=1,high=100)}

def sleep_row(r):
    r=r.get("dailySleepDTO",r)
    out={"date":day_of(r),"sleep_score":field(r,"sleepScores.overall.value","sleepScore","sleepScore.value",high=100)}
    for name,key in [("sleep_hours","sleepTimeSeconds"),("deep_hours","deepSleepSeconds"),("rem_hours","remSleepSeconds"),("light_hours","lightSleepSeconds"),("awake_hours","awakeSleepSeconds")]:
        v=field(r,key,high=86400)
        out[name]=v/3600 if v is not None and (name!="sleep_hours" or v>0) else None
    return out

def activity_row(r):
    ident=r["activityId"]
    if type(ident) not in (int,str) or not str(ident).isascii() or not str(ident).isdecimal() or int(ident)<=0:
        raise ValueError("Invalid activity identifier")
    day=date.fromisoformat(r["startTimeLocal"][:10]).isoformat()
    typ=r.get("activityType") or {}
    secs=field(r,"duration")
    return hashlib.sha256(str(int(ident)).encode()).hexdigest(), {"date":day,
        "sport":typ.get("typeKey") if isinstance(typ,dict) and isinstance(typ.get("typeKey"),str) else None,
        "duration_min":secs/60 if secs is not None else None,
        "load":field(r,"activityTrainingLoad","trainingLoad"),
        "aerobic_te":field(r,"aerobicTrainingEffect",high=5),
        "anaerobic_te":field(r,"anaerobicTrainingEffect",high=5),
        "avg_hr":field(r,"averageHR",low=25,high=250),
        "max_hr":field(r,"maxHR",low=25,high=250)}

def merge_row(target,row):
    old=target.setdefault(row["date"],{"date":row["date"]})
    old.update({k:v for k,v in row.items() if v is not None or k not in old})

def ranges_merge(ranges):
    out=[]
    for lo,hi in sorted(ranges):
        if out and date.fromisoformat(lo)<=date.fromisoformat(out[-1][1])+timedelta(days=1):
            out[-1][1]=max(hi,out[-1][1])
        else: out.append([lo,hi])
    return out

def chunks(start,end):
    while start<=end:
        hi=min(end,start+timedelta(days=27))
        yield start.isoformat(),hi.isoformat()
        start=hi+timedelta(days=1)

def sync_history(client,start,end,db):
    from .client import list_rows, normalize_hrv, SyncError, progress
    from .storage import load, atomic_save
    data=load(db)
    daily=data.setdefault("wellness",{})
    history=data.setdefault("activity_history",{})
    counts={"wellness_days":0,"sleep_days":0,"historical_hrv_days":0,"activity_summaries":0}
    progress(f"Historical summaries: {start} to {end}.")
    for lo,hi in chunks(start,end):
        progress(f"History chunk: {lo} to {hi}.")
        params={"startDate":lo,"endDate":hi}
        for path,wrappers,normalizer,target,count in [
            (None,(),None,data["hrv"],"historical_hrv_days"),
            (DAILY,("data","dailySummaries"),daily_row,daily,"wellness_days"),
            (SLEEP,("data","sleepSummaries"),sleep_row,daily,"sleep_days")]:
            progress(f"Fetching {count}: {lo} to {hi}.")
            try:
                rows=list(normalize_hrv(client.hrv(lo,hi))) if path is None else [normalizer(r) for r in list_rows(client.get(path,params),wrappers,count)]
                for row in rows:
                    if not lo<=row["date"]<=hi: raise ValueError("date outside requested range")
                    merge_row(target,row)
                counts[count]+=len(rows)
                atomic_save(data,db)
                progress(f"Saved {len(rows)} {count} observations.")
            except (KeyError,TypeError,ValueError) as e:
                raise SyncError(f"Unexpected {count} format for {lo}–{hi}; previously saved data retained.") from None
        seen=set()
        staged={}
        for offset in range(0,100_000,100):
            progress(f"Fetching historical activity summaries, offset {offset}.")
            rows=list_rows(client.activities(offset,lo,hi),("activities","activityList"),"activity history")
            n=len(seen)
            for r in rows:
                try: key,row=activity_row(r)
                except (KeyError,TypeError,ValueError): raise SyncError("Invalid historical activity summary.") from None
                if not lo<=row["date"]<=hi: raise SyncError("Historical activity lies outside requested range.")
                seen.add(key); staged[key]=row
            if len(rows)<100: break
            if len(seen)==n: raise SyncError("Repeated historical activity page.")
        else: raise SyncError("Historical activity pagination limit reached.")
        history.update(staged)
        counts["activity_summaries"]+=len(staged)
        data["activity_history_ranges"]=ranges_merge(data.get("activity_history_ranges",[])+[[lo,hi]])
        atomic_save(data,db)
        print(f"History: {lo} – {hi} ({len(staged)} activities)",flush=True)
    return counts
