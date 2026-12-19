"""T5–T6: tracking events and delivery metrics."""
from __future__ import annotations
import datetime as dt, json
from pathlib import Path
import pandas as pd
from .parsing import parse_datetime

def read_events(folder):
    rows=[]; seen=set(); stats={"files":0,"lines":0,"bad_lines":0,"duplicates":0,"events":0}
    for path in sorted(Path(folder).glob("*.jsonl")):
        stats["files"]+=1
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip(): continue
            stats["lines"]+=1
            try:
                obj=json.loads(line)
                if not isinstance(obj,dict): raise ValueError()
                vals=[obj.get(k) for k in ("event_id","shipment_id","type","ts")]
                if any(v is None or str(v).strip()=="" for v in vals): raise ValueError()
                ts=parse_datetime(vals[3])
                if ts is None: raise ValueError()
            except Exception:
                stats["bad_lines"]+=1; continue
            eid=str(vals[0])
            if eid in seen:
                stats["duplicates"]+=1; continue
            seen.add(eid)
            rows.append({"event_id":eid,"shipment_id":str(vals[1]),"type":str(vals[2]),"ts":ts})
    events=pd.DataFrame(rows,columns=["event_id","shipment_id","type","ts"])
    if not events.empty: events=events.sort_values(["ts","event_id"]).reset_index(drop=True)
    stats["events"]=len(events)
    return events,stats

def delivery_metrics(clean,events):
    rows=[]
    grouped={}
    if not events.empty:
        for _,e in events.iterrows():
            if str(e["type"]).casefold()=="delivered": grouped.setdefault(e["shipment_id"],[]).append(e["ts"])
    for _,s in clean.sort_values("shipment_id").iterrows():
        delivered=None
        if s["status"]!="cancelled":
            candidates=[t for t in grouped.get(s["shipment_id"],[]) if t>=s["created_at"]]
            if candidates: delivered=min(candidates)
        hours=round((delivered-s["created_at"]).total_seconds()/3600,2) if delivered is not None else None
        on_time=(delivered.date()<=s["promised_date"]) if delivered is not None and s["promised_date"] is not None else None
        rows.append({"shipment_id":s["shipment_id"],"delivered_at":delivered,"transit_hours":hours,"on_time":on_time})
    return pd.DataFrame(rows,columns=["shipment_id","delivered_at","transit_hours","on_time"])
