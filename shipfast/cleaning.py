"""T4: shipment cleaning."""
from __future__ import annotations
import json, pathlib
import pandas as pd
from .parsing import normalize_phone,parse_amount,parse_date,parse_datetime,parse_weight
CLEAN_COLUMNS=["shipment_id","customer_phone","carrier_code","origin_city","dest_city","created_at","promised_date","weight_kg","cost","currency","status","updated_at"]
def load_reference(data_dir):
 d=pathlib.Path(data_dir); return json.loads((d/"carriers.json").read_text(encoding="utf-8"))["carriers"],json.loads((d/"cities.json").read_text(encoding="utf-8"))
def read_shipments(path): return pd.read_csv(path,dtype=str,keep_default_na=False,encoding="utf-8")
def clean_shipments(raw,carriers,cities):
 carrier_set={str(c["code"]).strip().upper() for c in carriers}; lookup={}
 for canonical,aliases in cities.items():
  for name in [canonical]+(aliases or []): lookup[str(name).strip().casefold()]=canonical
 latest={}; rejects=[]
 for i,(_,row) in enumerate(raw.iterrows(),1):
  r={k:(v.strip() if isinstance(v,str) else v) for k,v in row.to_dict().items()}; sid=str(r.get("shipment_id","")).strip()
  if not sid: rejects.append({"row":i,"shipment_id":"","reason":"MISSING_ID"}); continue
  try: upd=parse_datetime(r.get("updated_at"))
  except ValueError: upd=None
  prev=latest.get(sid)
  if prev is None or (upd is not None and (prev[0] is None or upd>=prev[0])): latest[sid]=(upd,i,r)
 cleanrows=[]
 for sid,(upd,i,r) in latest.items():
  reason=None
  try:
   created=parse_datetime(r.get("created_at")); promised=parse_date(r.get("promised_date"))
   if created is None: raise ValueError()
  except (ValueError,TypeError): reason="BAD_DATE"
  if reason is None:
   try:
    weight=parse_weight(r.get("weight_kg"))
    if weight is None or weight<=0: raise ValueError()
   except (ValueError,TypeError): reason="BAD_WEIGHT"
  if reason is None:
   try:
    cost=parse_amount(r.get("cost"))
    if cost is None or cost<=0: raise ValueError()
   except (ValueError,TypeError): reason="BAD_COST"
  carrier=str(r.get("carrier_code","")).strip().upper()
  if reason is None and carrier not in carrier_set: reason="UNKNOWN_CARRIER"
  origin=lookup.get(str(r.get("origin_city","")).strip().casefold()); dest=lookup.get(str(r.get("dest_city","")).strip().casefold())
  if reason is None and (origin is None or dest is None): reason="UNKNOWN_CITY"
  status=str(r.get("status","")).strip().lower().replace("-","_").replace(" ","_")
  if status=="canceled": status="cancelled"
  if reason is None and status not in {"created","in_transit","delivered","cancelled","lost"}: reason="BAD_STATUS"
  if reason: rejects.append({"row":i,"shipment_id":sid,"reason":reason}); continue
  cleanrows.append(dict(shipment_id=sid,customer_phone=normalize_phone(r.get("customer_phone")),carrier_code=carrier,origin_city=origin,dest_city=dest,created_at=created,promised_date=promised,weight_kg=weight,cost=cost,currency=str(r.get("currency","")).strip().upper(),status=status,updated_at=upd))
 clean=pd.DataFrame(cleanrows,columns=CLEAN_COLUMNS).sort_values("shipment_id").reset_index(drop=True)
 rej=pd.DataFrame(rejects,columns=["row","shipment_id","reason"]).sort_values("row").reset_index(drop=True)
 return clean,rej
