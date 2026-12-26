#!/usr/bin/env python3
"""Rebuild the lost stage 1 inputs from Kalshi's public API (written 2026-12-26; NOT an original stage 1 file).

    python3 -I pull_rebuild.py <out folder>

Read-only, unauthenticated GETs. Writes, in the layout the original scripts expect:
    <out>/markets_KXBTCD.json   stands in for the lost G_quant_probe/data/markets_KXBTCD.json
    <out>/trades_J/             J's 20 events (every third 5pm event closing on or after 2026-09-05, as in J's pull_trades.py)
    <out>/tape/                 the 104 fresh events (selection rule of the original pull_tape.py)
Safe to re-run: finished files are kept. The original pullers are not reused because J's reads only /markets/trades, which
no longer serves these dates, and because this one checks every tape against the market's lifetime volume.
"""
import datetime as dt, gzip, json, os, sys, threading, time, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

K = "https://api.elections.kalshi.com/trade-api/v2"
WORKERS = 3
KEEP = ("ticker", "event_ticker", "close_time", "floor_strike", "result", "volume_fp", "expiration_value")
TRADE = ("created_time", "yes_price_dollars", "count_fp", "taker_side")
_lock, _next = threading.Lock(), [0.0]


def get(path, params, gap=0.07):
    url = K + path + "?" + urllib.parse.urlencode(params)
    for i in range(10):
        with _lock:
            now = time.time()
            wait = max(0.0, _next[0] - now)
            _next[0] = max(now, _next[0]) + gap
        time.sleep(wait)
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "research-probe/0.1", "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504):
                raise
            time.sleep(1 + i)
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            time.sleep(1 + i)
    raise RuntimeError(f"gave up on {url}")


def pages(path, params, key):
    out, cur = [], None
    while True:
        r = get(path, dict(params, cursor=cur) if cur else params)
        out += r.get(key) or []
        cur = r.get("cursor")
        if not cur or not r.get(key):
            return out


def event_markets(ev):
    ms = pages("/historical/markets", {"event_ticker": ev, "limit": 1000}, "markets")
    return ms or pages("/markets", {"event_ticker": ev, "limit": 1000}, "markets")


def pull(m, out):
    fn = os.path.join(out, m["ticker"] + ".json.gz")
    if os.path.exists(fn):
        return
    seen, trades = set(), []
    for path in ("/historical/trades", "/markets/trades"):
        for t in pages(path, {"ticker": m["ticker"], "limit": 1000}, "trades"):
            if t["trade_id"] not in seen:
                seen.add(t["trade_id"])
                trades.append({k: t.get(k) for k in TRADE})
        if abs(sum(float(t["count_fp"]) for t in trades) - float(m["volume_fp"])) < 0.005:
            break  # the tape already accounts for the market's whole lifetime volume
    with gzip.open(fn + ".tmp", "wt") as f:
        json.dump({"truncated": False, "trades": trades}, f)
    os.replace(fn + ".tmp", fn)


def main():
    root = sys.argv[1]
    os.makedirs(root, exist_ok=True)
    mfile = os.path.join(root, "markets_KXBTCD.json")
    with ThreadPoolExecutor(WORKERS) as ex:
        if not os.path.exists(mfile):
            days = [dt.date(2026, 7, 1) + dt.timedelta(i) for i in range(124)]
            ms = [m for l in ex.map(event_markets, [f"KXBTCD-{d.strftime('%y%b%d').upper()}17" for d in days]) for m in l]
            json.dump(ms, open(mfile, "w"))
        ms = json.load(open(mfile))
        evs = sorted({m["event_ticker"] for m in ms if m["close_time"] >= "2026-09-05"})
        j = set(evs[::3])
        big = [m for m in ms if float(m["volume_fp"]) >= 200 and m["result"] in ("yes", "no")]
        print(len(ms), "markets,", len({m["event_ticker"] for m in ms}), "events", flush=True)
        for name, sel in (("trades_J", [m for m in big if m["event_ticker"] in j]), ("tape", [m for m in big if m["event_ticker"] not in j])):
            out = os.path.join(root, name)
            os.makedirs(out, exist_ok=True)
            json.dump([{k: m.get(k) for k in KEEP} for m in sel], open(os.path.join(out, "_selected_markets.json"), "w"))
            print(name, len({m["event_ticker"] for m in sel}), "events", len(sel), "markets", flush=True)
            t0 = time.time()
            for i, _ in enumerate(ex.map(lambda m: pull(m, out), sel)):
                if i % 250 == 0:
                    print(" ", i, round(time.time() - t0), "s", flush=True)
    print("done", flush=True)


if __name__ == "__main__":
    main()
