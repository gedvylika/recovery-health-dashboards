"""Run locally with the official Garmin Personal API. No data is uploaded."""
import argparse
import os
import sys
import webbrowser
from datetime import date,timedelta
from pathlib import Path

from .client import GarminClient, SyncError, read_key, progress
from .wellness import sync_history
from .report import build

def default_home():
    if os.name=="nt":
        return Path(os.environ.get("LOCALAPPDATA",str(Path.home()/"AppData"/"Local")))/"RecoveryHealthDashboard"
    return Path(os.environ.get("XDG_DATA_HOME",str(Path.home()/".local"/"share")))/"recovery-health-dashboard"

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--home",type=Path,default=default_home(),help="Private profile folder outside repository. Use another folder for another Garmin account.")
    sub=parser.add_subparsers(dest="command",required=True)
    s=sub.add_parser("sync",help="Read Garmin summaries and rebuild dashboards.")
    s.add_argument("--days",type=int,default=30,help="Inclusive calendar-day lookback (default 30).")
    s.add_argument("--history-from",type=date.fromisoformat,help="First historical day (YYYY-MM-DD); overrides --days.")
    s.add_argument("--save-key",action="store_true",help="Enter key securely and keep it in this local profile.")
    sub.add_parser("build",help="Rebuild local reports without contacting Garmin.")
    o=sub.add_parser("open",help="Open previously generated reports.")
    o.add_argument("--hrv",action="store_true",help="Open long-term HRV instead of overview.")
    sub.add_parser("where",help="Print the local profile folder.")
    args=parser.parse_args(argv)
    home=args.home.expanduser().resolve()
    db=home/"data"/"garmin.json"
    out=home/"report"
    try:
        if args.command=="where": print(home); return 0
        if args.command=="open":
            destination=out/("hrv.html" if args.hrv else "index.html")
            if not destination.is_file():
                print("No dashboards yet. Run sync or build first.",file=sys.stderr);return 1
            if os.name=="nt": os.startfile(str(destination))
            elif not webbrowser.open(destination.as_uri()): print(destination)
            return 0
        if args.command=="sync":
            progress("Starting standalone recovery sync.")
            today=date.today()
            if not 1<=args.days<=730: parser.error("--days must be 1–730")
            start=args.history_from or today-timedelta(days=args.days-1)
            if start>today: parser.error("--history-from must not be in the future")
            if args.save_key and db.exists():
                print("Only use a replacement key for the SAME Garmin account. For another account, use a separate --home.")
            progress(f"Sync range: {start} to {today}. Loading credentials...")
            key=read_key(home/"garmin-key",args.save_key,allow_env=False)
            client=GarminClient(key)
            del key
            counts=sync_history(client,start,today,db)
            print("Sync complete:",", ".join(f"{k}={v}" for k,v in counts.items()),flush=True)
        progress("Building offline dashboards and CSV reports...")
        payload=build(db,out)
        measured=sum(r.get("overnight_ms") is not None for r in payload["days"])
        print(f"Built reports: {len(payload['days'])} calendar days; {measured} measured HRV nights. Open {out/'index.html'}")
        return 0
    except KeyboardInterrupt:
        print("Cancelled. Completed import chunks remain saved.",file=sys.stderr);return 130
    except (SyncError,OSError,ValueError,UnicodeError,TypeError,KeyError) as e:
        print(str(e) if isinstance(e,SyncError) else "Local file or data format error; no credentials logged.",file=sys.stderr)
        return 1
