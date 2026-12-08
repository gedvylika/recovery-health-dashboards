"""Build reusable HTML and CSV reports without network calls."""
import csv
from pathlib import Path
from .analytics import daily_series, monthly, cycle_analysis
from .charts import render
from .storage import load
from . import __version__

def round_tree(value):
    if isinstance(value,float): return round(value,3)
    if isinstance(value,list): return [round_tree(v) for v in value]
    if isinstance(value,dict): return {k:round_tree(v) for k,v in value.items()}
    return value

def write_csv(path, rows):
    fields=list(dict.fromkeys(k for row in rows for k in row))
    with Path(path).open("w",encoding="utf-8",newline="") as f:
        if not fields: return
        writer=csv.DictWriter(f,fields)
        writer.writeheader()
        writer.writerows(rows)

def build_payload(rows, version=__version__):
    return round_tree({"days":rows,"months":monthly(rows),"cycles":cycle_analysis(rows),"kpi_version":version})

def write_reports(payload, out, *, overview_filename="index.html", **render_options):
    """Extension apps can add columns or panels and override navigation."""
    out=Path(out)
    out.mkdir(parents=True,exist_ok=True)
    for filename,rows in [
        ("wellness-daily",payload["days"]),("hrv-monthly",payload["months"]),
        ("hrv-cycle-scan",payload["cycles"]["scan"]),("hrv-autocorrelation",payload["cycles"]["acf"])]:
        write_csv(out/(filename+".csv"),rows)
    for filename,page in [(overview_filename,"adaptation"),("hrv.html","hrv")]:
        (out/filename).write_text(render(payload,page,**render_options),encoding="utf-8")

def build(db,out):
    payload=build_payload(daily_series(load(db)))
    write_reports(payload,out)
    return payload
