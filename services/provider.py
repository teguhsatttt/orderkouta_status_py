
import json, httpx
from urllib.parse import urljoin

def dig(obj, path: str):
    cur = obj
    for p in path.split("."):
        if not isinstance(cur, dict) or p not in cur: return None
        cur = cur[p]
    return cur

def _apply_api_key(pcfg: dict, params: dict, headers: dict):
    api = pcfg.get("api_key") or {}
    val = api.get("value")
    if not val: return
    send_in = (api.get("send_in") or "header").lower()
    if send_in == "header":
        name = api.get("header_name") or "x-api-key"
        headers[name] = val
    else:
        name = api.get("query_name") or "apikey"
        params[name] = val

class OrkutProvider:
    def __init__(self, cfg: dict):
        self.cfg = cfg
        pv = cfg["provider"]
        self.base = pv["base_url"].rstrip("/") + "/"
        self.paths = pv["paths"]
        self.http_method = { "create": pv.get("http_method",{}).get("create","GET").upper(),
                             "status": pv.get("http_method",{}).get("status","GET").upper() }
        self.merchant = pv.get("merchant")
        self.codeqr = pv.get("codeqr")
        self.auth = pv.get("auth", {"mode":"none"})
        self.key_param = pv.get("key_param","keyorkut")
        self.key_candidates = pv.get("key_candidates", ["keyorkut","order_id"])
        self.qr_candidates = pv.get("qr_candidates", ["qrcode","qr"])
        self.success_markers = [s.lower() for s in pv.get("success_markers", ["paid","success"])]
        self.http = httpx.Client(timeout=20)

    def _url(self, path): return urljoin(self.base, path.lstrip("/"))
    def _is_paid(self, resp: dict) -> bool:
        s = json.dumps(resp, ensure_ascii=False).lower()
        return any(x in s for x in self.success_markers)

    def create_payment(self, amount: int, note: str="") -> dict:
        url = self._url(self.paths["create"])
        params, headers = {"amount": amount}, {}
        if self.codeqr: params["codeqr"] = self.codeqr
        _apply_api_key(self.cfg["provider"], params, headers)
        mode = self.auth.get("mode","none")

        if self.http_method["create"] == "GET":
            if mode == "basic":
                r = self.http.get(url, params=params, headers=headers, auth=(self.auth.get("username"), self.auth.get("password")))
            elif mode == "body":
                params.update({"auth_username": self.auth.get("username"), "auth_token": self.auth.get("password")})
                r = self.http.get(url, params=params, headers=headers)
            else:
                r = self.http.get(url, params=params, headers=headers)
        else:
            body = {"amount": amount, "note": note}
            if mode == "body":
                body.update({"auth_username": self.auth.get("username"), "auth_token": self.auth.get("password")})
            if mode == "basic":
                r = self.http.post(url, json=body, headers=headers, auth=(self.auth.get("username"), self.auth.get("password")))
            else:
                r = self.http.post(url, json=body, headers=headers)
        r.raise_for_status()
        return r.json()

    def extract_key_qr(self, resp: dict):
        key = None
        for k in self.key_candidates:
            v = dig(resp, k) if "." in k else resp.get(k)
            if v: key = v; break
        qr = None
        for k in self.qr_candidates:
            v = dig(resp, k) if "." in k else resp.get(k)
            if v: qr = v; break
        return key, qr

    def cek_status(self, key_value: str) -> dict:
        url = self._url(self.paths["status"])
        params, headers = { self.key_param: key_value }, {}
        if self.merchant: params["merchant"] = self.merchant
        _apply_api_key(self.cfg["provider"], params, headers)
        mode = self.auth.get("mode","none")

        if self.http_method["status"] == "GET":
            if mode == "basic":
                r = self.http.get(url, params=params, headers=headers, auth=(self.auth.get("username"), self.auth.get("password")))
            elif mode == "body":
                params.update({"auth_username": self.auth.get("username"), "auth_token": self.auth.get("password")})
                r = self.http.get(url, params=params, headers=headers)
            else:
                r = self.http.get(url, params=params, headers=headers)
        else:
            body = dict(params)
            if mode == "body":
                body.update({"auth_username": self.auth.get("username"), "auth_token": self.auth.get("password")})
            if mode == "basic":
                r = self.http.post(url, json=body, headers=headers, auth=(self.auth.get("username"), self.auth.get("password")))
            else:
                r = self.http.post(url, json=body, headers=headers)
        r.raise_for_status()
        return r.json()

    def is_paid(self, status_resp: dict) -> bool:
        return self._is_paid(status_resp)
