# Read-only public GETs of Kalshi trade prints for a sample of settled KXBTCD daily (5pm ET) events.
import sys, json, time, urllib.request, urllib.parse, urllib.error, os, gzip
mkt_file, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
K="https://api.elections.kalshi.com/trade-api/v2"
def get(url):
    for i in range(6):
        try:
            req=urllib.request.Request(url, headers={"User-Agent":"research-probe/0.1","Accept":"application/json"})
            with urllib.request.urlopen(req, timeout=60) as r:
                time.sleep(0.3); return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            time.sleep(3*(i+1) if e.code==429 else 1)
            if e.code not in (429,500,502,503,504): return None
        except Exception: time.sleep(3*(i+1))
ms=json.load(open(mkt_file))
evs=sorted({m["event_ticker"] for m in ms if m["close_time"]>="2026-09-05" and m["event_ticker"].endswith("17")})
evs=evs[::3]
sel=[m for m in ms if m["event_ticker"] in evs and float(m["volume_fp"])>=200]
json.dump([{k:m[k] for k in ("ticker","event_ticker","close_time","floor_strike","result","volume_fp","expiration_value")} for m in sel], open(os.path.join(out,"_selected_markets.json"),"w"))
print(len(evs),"events",len(sel),"markets",flush=True)
t0=time.time()
for i,m in enumerate(sel):
    fn=os.path.join(out, m["ticker"]+".json.gz")
    if os.path.exists(fn): continue
    trades=[]; cur=None
    for p in range(80):
        q={"ticker":m["ticker"],"limit":1000}
        if cur: q["cursor"]=cur
        d=get(K+"/markets/trades?"+urllib.parse.urlencode(q))
        if not d: break
        trades+= [{k:t.get(k) for k in ("created_time","yes_price_dollars","count_fp","taker_side")} for t in d.get("trades",[])]
        cur=d.get("cursor")
        if not cur: break
    with gzip.open(fn,"wt") as f: json.dump({"truncated": bool(cur), "trades": trades}, f)
    if i%25==0: print(i, m["ticker"], len(trades), round(time.time()-t0), flush=True)
print("done", round(time.time()-t0))
