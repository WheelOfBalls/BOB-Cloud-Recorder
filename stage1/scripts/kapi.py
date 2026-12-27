# Read-only, unauthenticated GETs against Kalshi's public market-data API. No account, no orders.
import json, time, urllib.request, urllib.parse, urllib.error
K = "https://api.elections.kalshi.com/trade-api/v2"
_last = [0.0]
def get(path, params=None, min_gap=0.22):
    url = K + path + ("?" + urllib.parse.urlencode(params) if params else "")
    for i in range(8):
        w = min_gap - (time.time() - _last[0])
        if w > 0: time.sleep(w)
        _last[0] = time.time()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "research-probe/0.1", "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(2 * (i + 1)); continue
            if e.code in (500, 502, 503, 504): time.sleep(2); continue
            return {"_error": e.code, "_body": e.read().decode()[:300]}
        except Exception as e:
            if "CERTIFICATE_VERIFY_FAILED" in str(e): return {"_error": f"tls: {e}"}  # a filter or interception, not a transient fault
            time.sleep(2 * (i + 1))
    return {"_error": "retries"}
