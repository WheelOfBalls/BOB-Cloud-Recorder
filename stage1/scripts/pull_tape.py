# Full public trade tape for the KXBTCD daily events J did not use. Read-only GETs. Stops on any network failure.
import sys, os, json, gzip, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kapi import get
gfile, jsel, out = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(out, exist_ok=True)
d = json.load(open(gfile)); ms = d if isinstance(d, list) else d["markets"]
jev = {m["event_ticker"] for m in json.load(open(jsel))}
sel = [m for m in ms if m["event_ticker"].endswith("17") and m["event_ticker"] not in jev and float(m["volume_fp"]) >= 200 and m["result"] in ("yes", "no")]
keep = ("ticker", "event_ticker", "close_time", "floor_strike", "result", "volume_fp", "expiration_value")
json.dump([{k: m.get(k) for k in keep} for m in sel], open(os.path.join(out, "_selected_markets.json"), "w"))
print(len({m["event_ticker"] for m in sel}), "events", len(sel), "markets", flush=True)
t0 = time.time(); total = 0
for i, m in enumerate(sel):
    fn = os.path.join(out, m["ticker"] + ".json.gz")
    if os.path.exists(fn): continue
    seen, trades, trunc = set(), [], False
    for path in ("/historical/trades", "/markets/trades"):
        cur = None
        for p in range(400):
            q = {"ticker": m["ticker"], "limit": 1000}
            if cur: q["cursor"] = cur
            r = get(path, q)
            if "_error" in r: sys.exit(f"stopping at {m['ticker']}: {r['_error']}")
            for t in r.get("trades", []):
                if t["trade_id"] not in seen:
                    seen.add(t["trade_id"]); trades.append({k: t.get(k) for k in ("created_time", "yes_price_dollars", "count_fp", "taker_side")})
            cur = r.get("cursor")
            if not cur or not r.get("trades"): cur = None; break
        trunc = trunc or bool(cur)
    with gzip.open(fn, "wt") as f: json.dump({"truncated": trunc, "trades": trades}, f)
    total += len(trades)
    if i % 100 == 0: print(i, m["ticker"], len(trades), total, round(time.time() - t0), flush=True)
print("done", total, round(time.time() - t0), flush=True)
