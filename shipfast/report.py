"""T8: carrier report."""
from __future__ import annotations
import pandas as pd
REPORT_COLUMNS=["carrier_code","carrier_name","shipments","delivered","on_time_rate","avg_transit_hours","revenue_usd"]
def carrier_report(clean,metrics,carriers,get_rate):
    merged=clean.merge(metrics,on="shipment_id",how="left") if not clean.empty else clean.copy()
    rows=[]
    for c in carriers:
        code=str(c["code"]).strip().upper()
        subset=merged[(merged["carrier_code"]==code)&(merged["status"]!="cancelled")] if not merged.empty else merged
        n=len(subset)
        delivered=subset[subset["delivered_at"].notna()] if n else subset
        known=subset[subset["on_time"].notna()] if n else subset
        rate=round(float(known["on_time"].astype(bool).mean()),4) if len(known) else None
        avg=round(float(delivered["transit_hours"].dropna().mean()),2) if len(delivered) and delivered["transit_hours"].notna().any() else None
        revenue=0.0
        for _,s in subset.iterrows():
            revenue+=float(s["cost"])/float(get_rate(s["created_at"].date(),s["currency"]))
        rows.append({"carrier_code":code,"carrier_name":c["name"],"shipments":n,"delivered":len(delivered),
                     "on_time_rate":rate,"avg_transit_hours":avg,"revenue_usd":round(revenue,2)})
    return pd.DataFrame(rows,columns=REPORT_COLUMNS).sort_values("carrier_code").reset_index(drop=True)
