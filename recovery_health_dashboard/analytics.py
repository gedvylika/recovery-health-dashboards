"""Calendar-aligned wellness trends and exploratory HRV periodicity."""
from collections import defaultdict
from datetime import date,timedelta
from statistics import mean,median,pstdev
from math import sin,cos,pi,sqrt

WINDOWS=(7,28,90,180,365)

def rolling(rows,key,window,fn=mean,coverage=.6):
    result=[]
    for i in range(len(rows)):
        vals=[r[key] for r in rows[max(0,i-window+1):i+1] if r.get(key) is not None]
        result.append(fn(vals) if len(vals)>=window*coverage else None)
    return result

def daily_series(g, extra_dates=(), fit_activities=()):
    """General calendar series; caller may extend date span and supply FIT fallback summaries."""
    h=g.get("hrv",{}); w=g.get("wellness",{}); a=defaultdict(list)
    ranges=g.get("activity_history_ranges",[])
    def covered(d): return any(lo<=d<=hi for lo,hi in ranges)
    for r in g.get("activity_history",{}).values(): a[r["date"]].append(r)
    for r in fit_activities:
        if not covered(r["date"]):
            a[r["date"]].append({"load":r.get("training_load_peak"),"duration_min":r.get("duration_min")})
    days=set(h)|set(w)|set(a)|set(extra_dates)|{d for interval in ranges for d in interval}
    if not days:return []
    start=date.fromisoformat(min(days)); end=date.fromisoformat(max(days))
    rows=[]
    for i in range((end-start).days+1):
        d=(start+timedelta(days=i)).isoformat()
        ar=a[d]
        loads=[r["load"] for r in ar if r.get("load") is not None]
        row={**w.get(d,{}),**h.get(d,{}),"date":d,"activity_count":len(ar) if ar or covered(d) else None,
             "activity_coverage":covered(d),"load_missing":len(ar)-len(loads),
             "load":sum(loads) if covered(d) and len(loads)==len(ar) else None,
             "recorded_load":sum(loads) if loads else None,
             "activity_duration_min":sum(r["duration_min"] for r in ar) if covered(d) and all(r.get("duration_min") is not None for r in ar) else None}
        rows.append(row)
    for window in WINDOWS:
        for key in ("overnight_ms","resting_hr","sleep_hours","sleep_score","stress_avg","steps","battery_max","battery_min","respiration_avg"):
            if window not in (7,28) and key!="overnight_ms":continue
            vals=rolling(rows,key,window)
            for row,val in zip(rows,vals):row[f"{key}_{window}"]=val
    for r,v in zip(rows,rolling(rows,"sleep_hours",28,pstdev)):r["sleep_duration_sd_28"]=v
    for win in (7,28):
        for i,r in enumerate(rows):
            block=rows[max(0,i-win+1):i+1]
            r[f"load_{win}"]=sum(b["load"] for b in block) if len(block)==win and all(b["load"] is not None for b in block) else None
            r[f"activity_duration_{win}"]=sum(b["activity_duration_min"] for b in block) if len(block)==win and all(b["activity_duration_min"] is not None for b in block) else None
    for r in rows:
        baseline=r.get("overnight_ms_90"); val=r.get("overnight_ms_7")
        r["hrv_deviation_pct"]=100*(val/baseline-1) if val is not None and baseline else None
    return rows

def detrend(x,y):
    mx=mean(x); my=mean(y); den=sum((t-mx)**2 for t in x)
    slope=sum((t-mx)*(v-my) for t,v in zip(x,y))/den if den else 0
    return [v-my-slope*(t-mx) for t,v in zip(x,y)]

def cycle_analysis(rows):
    # Weekly medians; use actual week indices rather than compress missing weeks.
    weeks=defaultdict(list)
    measured=[r for r in rows if r.get("overnight_ms") is not None]
    for r in measured:
        d=date.fromisoformat(r["date"]); week=d.toordinal()-(d.weekday())
        weeks[week].append(r["overnight_ms"])
    samples=sorted((w,median(v)) for w,v in weeks.items() if len(v)>=4)
    if not samples:return {"reason":"No weeks with at least four measured nights.","scan":[],"acf":[],"peaks":[]}
    span=samples[-1][0]-samples[0][0]; coverage=len(samples)/(span/7+1)
    result={"weeks":len(samples),"coverage":coverage,"span_days":span,"scan":[],"acf":[],"peaks":[]}
    if span<90 or len(samples)<13 or coverage<.6:
        result["reason"]="Need at least 90 calendar days, 13 qualifying weeks and 60% weekly coverage."
        return result
    x=[w-samples[0][0] for w,v in samples]; y=detrend(x,[v for w,v in samples])
    ss=sum(v*v for v in y)
    if ss<1e-8:
        result["reason"]="No measurable detrended variation."
        return result
    maxp=min(730,span//3)
    for p in range(21,maxp+1):
        a=detrend(x,[sin(2*pi*t/p) for t in x]); b=detrend(x,[cos(2*pi*t/p) for t in x])
        aa=sum(v*v for v in a); bb=sum(v*v for v in b); ab=sum(v*w for v,w in zip(a,b))
        ay=sum(v*w for v,w in zip(a,y)); by=sum(v*w for v,w in zip(b,y))
        det=aa*bb-ab*ab
        if det>1e-10:
            u=(ay*bb-by*ab)/det; v=(by*aa-ay*ab)/det
            result["scan"].append({"period":p,"score":max(0,min(1,(u*ay+v*by)/ss)),"amplitude_ms":sqrt(u*u+v*v),"cycles":span/p})
    byweek=dict(zip(x,y))
    for lag in range(7,maxp+1,7):
        pairs=[(v,byweek[t+lag]) for t,v in byweek.items() if t+lag in byweek]
        if len(pairs)<10:continue
        a,b=zip(*pairs); ma=mean(a); mb=mean(b)
        den=sqrt(sum((v-ma)**2 for v in a)*sum((v-mb)**2 for v in b))
        if den:result["acf"].append({"lag":lag,"correlation":sum((v-ma)*(w-mb) for v,w in pairs)/den,"pairs":len(pairs)})
    scan=result["scan"]
    peaks=[v for i,v in enumerate(scan) if 0<i<len(scan)-1 and v["score"]>=scan[i-1]["score"] and v["score"]>=scan[i+1]["score"]]
    for p in sorted(peaks,key=lambda v:v["score"],reverse=True):
        if all(abs(p["period"]-q["period"])>=max(7,q["period"]*.15) for q in result["peaks"]):
            result["peaks"].append(p)
        if len(result["peaks"])==5:break
    result["reason"]="Exploratory only: high scores can reflect slow drift, autocorrelation, seasonality or measurement changes. No significance test or confirmed cycle."
    return result

def monthly(rows):
    groups=defaultdict(list)
    for r in rows:groups[r["date"][:7]].append(r)
    out=[]
    for m,rs in groups.items():
        vals=[r["overnight_ms"] for r in rs if r.get("overnight_ms") is not None]
        d=date.fromisoformat(m+"-01"); next_month=(d.replace(day=28)+timedelta(days=4)).replace(day=1); days=(next_month-d).days
        out.append({"month":m,"n":len(vals),"days":days,"mean_ms":mean(vals) if len(vals)>=days*.6 else None})
    return out
