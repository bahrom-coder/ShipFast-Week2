"""T1–T3: parsing helpers."""
from __future__ import annotations
import datetime as dt, re
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from zoneinfo import ZoneInfo

EMPTY={"","-","n/a","na","null","none"}
def _empty(v):
    return v is None or (isinstance(v,str) and v.strip().casefold() in EMPTY)

def parse_amount(value) -> Decimal | None:
    if _empty(value): return None
    if isinstance(value, bool): raise ValueError("invalid amount")
    if isinstance(value,(int,Decimal)):
        try: return Decimal(str(value)).quantize(Decimal("0.01"))
        except Exception as e: raise ValueError("invalid amount") from e
    if not isinstance(value,str): raise ValueError("invalid amount")
    s=value.strip()
    s=re.sub(r"(?i)so'm|som|UZS|USD|KZT|\$","",s)
    s=re.sub(r"[\s\u00a0\u202f\u2009]","",s)
    if not s or s in EMPTY: return None
    sign=""
    if s.startswith(("+","-")):
        if s[0]=="-": sign="-"
        s=s[1:]
    if not s or not re.fullmatch(r"[0-9.,]+",s): raise ValueError("invalid amount")
    if "." in s and "," in s:
        dec="." if s.rfind(".")>s.rfind(",") else ","
        thou="," if dec=="." else "."
        if s.count(dec)!=1: raise ValueError("invalid amount")
        left,right=s.rsplit(dec,1)
        if not right.isdigit() or len(right) not in (1,2): raise ValueError("invalid amount")
        if thou in left:
            groups=left.split(thou)
            if not (1<=len(groups[0])<=3 and all(len(g)==3 for g in groups[1:]) and all(g.isdigit() for g in groups)): raise ValueError("invalid amount")
        elif not left.isdigit(): raise ValueError("invalid amount")
        normalized=left.replace(thou,"")+"."+right
    elif "." in s or "," in s:
        sep="." if "." in s else ","
        parts=s.split(sep)
        if len(parts)==2 and len(parts[1]) in (1,2):
            if not all(p.isdigit() for p in parts): raise ValueError("invalid amount")
            normalized=parts[0]+"."+parts[1]
        elif len(parts)>=2 and all(p.isdigit() for p in parts) and 1<=len(parts[0])<=3 and all(len(p)==3 for p in parts[1:]):
            normalized="".join(parts)
        else: raise ValueError("invalid amount")
    else:
        if not s.isdigit(): raise ValueError("invalid amount")
        normalized=s
    try: return Decimal(sign+normalized).quantize(Decimal("0.01"))
    except (InvalidOperation,ValueError) as e: raise ValueError("invalid amount") from e

def parse_datetime(value):
    if _empty(value): return None
    if isinstance(value,dt.datetime):
        x=value
    else:
        s=str(value).strip()
        if re.fullmatch(r"\d{9,11}",s):
            x=dt.datetime.fromtimestamp(int(s),tz=dt.timezone.utc)
        else:
            x=None
            for fmt in ("%d.%m.%Y %H:%M:%S","%d.%m.%Y %H:%M","%m/%d/%Y %H:%M:%S","%m/%d/%Y %H:%M","%Y-%m-%d %H:%M:%S","%Y-%m-%d %H:%M"):
                try: x=dt.datetime.strptime(s,fmt); break
                except ValueError: pass
            if x is None:
                try:
                    iso=s[:-1]+"+00:00" if s.endswith(("Z","z")) else s
                    x=dt.datetime.fromisoformat(iso)
                    if "T" not in s and " " not in s: raise ValueError()
                    if x.tzinfo is None and not re.search(r"\d{2}:\d{2}",s): raise ValueError()
                except ValueError: raise ValueError("invalid datetime")
    if x.tzinfo is not None: x=x.astimezone(dt.timezone(dt.timedelta(hours=5))).replace(tzinfo=None)
    return x

def parse_date(value):
    if _empty(value): return None
    if isinstance(value,dt.datetime): return value.date()
    if isinstance(value,dt.date): return value
    s=str(value).strip()
    for f in ("%Y-%m-%d","%d.%m.%Y","%m/%d/%Y"):
        try:return dt.datetime.strptime(s,f).date()
        except ValueError:pass
    raise ValueError("invalid date")

def parse_weight(value):
    if _empty(value): return None
    if isinstance(value,(int,float,Decimal)): return round(float(value),3)
    if not isinstance(value,str): raise ValueError("invalid weight")
    s=value.strip()
    m=re.fullmatch(r"([+-]?(?:\d+(?:[.,]\d+)?|[.,]\d+))\s*(kg|g)?",s,re.I)
    if not m: raise ValueError("invalid weight")
    n=float(m.group(1).replace(",",".")); 
    if (m.group(2) or "kg").lower()=="g": n/=1000
    return round(n,3)

def normalize_phone(value):
    if _empty(value): return None
    digits=re.sub(r"\D","",str(value))
    if len(digits)==12 and digits.startswith("998"): return "+"+digits
    if len(digits)==9:return "+998"+digits
    if len(digits)==10 and digits.startswith("8"):return "+998"+digits[-9:]
    return None
