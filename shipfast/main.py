"""T10: the ShipFast pipeline."""
from __future__ import annotations
import argparse, sys, json
from pathlib import Path
import pandas as pd
from .cleaning import load_reference,read_shipments,clean_shipments
from .events import read_events,delivery_metrics
from .api import ApiClient
from .report import carrier_report
from .load import load_shipments

def _csv_clean(df,path):
    out=df.copy()
    for c in ("created_at","updated_at"):
        if c in out: out[c]=out[c].map(lambda x:x.strftime("%Y-%m-%d %H:%M:%S") if x is not None and not pd.isna(x) else "")
    if "promised_date" in out: out["promised_date"]=out["promised_date"].map(lambda x:x.strftime("%Y-%m-%d") if x is not None and not pd.isna(x) else "")
    if "weight_kg" in out: out["weight_kg"]=out["weight_kg"].map(lambda x:f"{x:.3f}" if x is not None and not pd.isna(x) else "")
    if "cost" in out: out["cost"]=out["cost"].map(lambda x:f"{x:.2f}" if x is not None and not pd.isna(x) else "")
    out.to_csv(path,index=False)
def main(argv=None):
    ap=argparse.ArgumentParser()
    ap.add_argument("--data",required=True); ap.add_argument("--out",required=True)
    ap.add_argument("--api-url",required=True); ap.add_argument("--api-key",required=True)
    ap.add_argument("--dsn")
    a=ap.parse_args(argv)
    data=Path(a.data); out=Path(a.out); out.mkdir(parents=True,exist_ok=True)
    carriers,cities=load_reference(data)
    raw=read_shipments(data/"shipments.csv")
    clean,rejects=clean_shipments(raw,carriers,cities)
    events,event_stats=read_events(data/"events")
    metrics=delivery_metrics(clean,events)
    client=ApiClient(a.api_url,a.api_key)
    report=carrier_report(clean,metrics,carriers,client.get_rate)
    customers=client.get_all_customers()
    if a.dsn: load_shipments(clean,a.dsn)
    _csv_clean(clean,out/"clean_shipments.csv")
    rejects.to_csv(out/"rejects.csv",index=False)
    m=metrics.copy()
    m["delivered_at"]=m["delivered_at"].map(lambda x:x.strftime("%Y-%m-%d %H:%M:%S") if x is not None and not pd.isna(x) else "")
    m["transit_hours"]=m["transit_hours"].map(lambda x:f"{x:.2f}" if x is not None and not pd.isna(x) else "")
    m["on_time"]=m["on_time"].map(lambda x:str(bool(x)).lower() if x is not None and not pd.isna(x) else "")
    m.to_csv(out/"delivery_metrics.csv",index=False)
    r=report.copy()
    for c in ("on_time_rate",): r[c]=r[c].map(lambda x:f"{x:.4f}" if x is not None and not pd.isna(x) else "")
    for c in ("avg_transit_hours","revenue_usd"): r[c]=r[c].map(lambda x:f"{x:.2f}" if x is not None and not pd.isna(x) else "")
    r.to_csv(out/"carrier_report.csv",index=False)
    summary={"rows_read":len(raw),"clean":len(clean),"rejected":len(rejects),
      "rejects_by_reason":rejects["reason"].value_counts().sort_index().to_dict() if len(rejects) else {},
      "events":event_stats,"customers":len(customers)}
    (out/"summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf-8")
    return 0
if __name__=="__main__": sys.exit(main())
