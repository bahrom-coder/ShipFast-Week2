"""T9: idempotent PostgreSQL load."""
from __future__ import annotations

import pandas as pd
DDL="""
CREATE SCHEMA IF NOT EXISTS shipfast;
CREATE TABLE IF NOT EXISTS shipfast.shipments (
shipment_id text PRIMARY KEY, customer_phone text, carrier_code text NOT NULL,
origin_city text NOT NULL, dest_city text NOT NULL, created_at timestamp NOT NULL,
promised_date date, weight_kg numeric(10,3) NOT NULL, cost numeric(14,2) NOT NULL,
currency char(3) NOT NULL, status text NOT NULL, updated_at timestamp NOT NULL);
"""
def load_shipments(clean,dsn):
 import psycopg
 cols=["shipment_id","customer_phone","carrier_code","origin_city","dest_city","created_at","promised_date","weight_kg","cost","currency","status","updated_at"]
 sql=f"INSERT INTO shipfast.shipments ({', '.join(cols)}) VALUES ({', '.join(['%s']*len(cols))}) ON CONFLICT (shipment_id) DO UPDATE SET {', '.join(f'{c}=EXCLUDED.{c}' for c in cols if c!='shipment_id')} WHERE EXCLUDED.updated_at > shipfast.shipments.updated_at"
 with psycopg.connect(dsn) as conn:
  conn.execute(DDL)
  if not clean.empty:
   vals=[tuple(None if pd.isna(r[c]) else r[c] for c in cols) for _,r in clean.iterrows()]
   with conn.cursor() as cur: cur.executemany(sql,vals)
