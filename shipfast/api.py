"""T7: client for the ShipFast partner API."""
from __future__ import annotations
import datetime as dt, time
import requests

class ApiError(Exception):
    def __init__(self,status,message=""):
        super().__init__(f"API error {status}: {message}"); self.status=status

class ApiClient:
    def __init__(self,base_url,api_key,timeout=2.0,max_retries=4,backoff=0.5,sleep=time.sleep):
        self.base_url=base_url.rstrip("/"); self.api_key=api_key; self.timeout=timeout
        self.max_retries=max_retries; self.backoff=backoff; self.sleep=sleep
        self.session=requests.Session(); self._rates={}
    def get_json(self,path,params=None):
        last_status=None
        for attempt in range(self.max_retries+1):
            try:
                response=self.session.get(self.base_url+path,params=params,headers={"X-API-Key":self.api_key},timeout=self.timeout)
                status=response.status_code
                if status==200:
                    try:return response.json()
                    except Exception as e: raise ApiError(status,"invalid JSON") from e
                if status not in (429,500,502,503,504): raise ApiError(status,response.text)
                last_status=status
                if attempt>=self.max_retries: break
                retry=response.headers.get("Retry-After")
                try: wait=float(retry) if retry is not None else self.backoff*(2**attempt)
                except ValueError: wait=self.backoff*(2**attempt)
            except (requests.Timeout,requests.ConnectionError) as e:
                last_status=None
                if attempt>=self.max_retries: raise ApiError(None,str(e)) from e
                wait=self.backoff*(2**attempt)
            self.sleep(wait)
        raise ApiError(last_status,"retries exhausted")
    def get_rates(self,day):
        if day in self._rates:return self._rates[day]
        for offset in range(8):
            target=day-dt.timedelta(days=offset)
            try:
                body=self.get_json("/rates",params={"date":target.isoformat()})
                rates=body.get("rates")
                if isinstance(rates,dict):
                    self._rates[day]=rates
                    return rates
            except ApiError as e:
                if e.status!=404: raise
        raise ApiError(404,"no rates in previous 7 days")
    def get_rate(self,day,currency):
        cur=str(currency).strip().upper()
        if cur=="USD":return 1.0
        rates=self.get_rates(day)
        try:return float(rates[cur])
        except (KeyError,TypeError,ValueError) as e: raise ApiError(None,f"missing rate for {cur}") from e
    def get_all_customers(self):
        out=[]; page=1
        while page is not None:
            body=self.get_json("/customers",params={"page":page})
            out.extend(body.get("items",[]))
            page=body.get("next_page")
        return out
