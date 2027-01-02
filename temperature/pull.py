"""Download the unseen temperature sample defined in PREREGISTRATION_temperature.md.

Read-only, unauthenticated GETs against Kalshi's public API. No account, no orders.
Prices go to snapshots.jsonl, settlements to outcomes.json. Settlements are never printed or summarised here.
Any request that keeps failing stops the run with an error, so a failed download can't look like missing data.
"""
import collections, datetime as D, json, os, sys, time, urllib.error, urllib.parse, urllib.request

BASE = "https://api.elections.kalshi.com/trade-api/v2"
CITIES = "NY CHI MIA AUS PHIL DEN LAX TATL TBOS TDC TSEA TPHX TDAL TMIN THOU TSFO TLV TNOLA TOKC TSATX".split()
PERIODS = ((D.date(2025, 7, 1), D.date(2026, 6, 30)), (D.date(2026, 11, 2), D.date(2026, 12, 31)))
GAP = 0.3          # seconds between requests, about 3 per second
_last = [0.0]


def get(path, params):
    url = BASE + path + "?" + urllib.parse.urlencode(params)
    for i in range(14):
        wait = GAP - (time.time() - _last[0])
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "research-probe/0.2"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504):
                sys.exit(f"HTTP {e.code} on {path}")
        except (urllib.error.URLError, TimeoutError, ConnectionError, json.JSONDecodeError):
            pass
        time.sleep(min(1 + i, 20))
    sys.exit(f"gave up on {path}")


def ts(s):
    return int(D.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp())


def obs_date(ticker):
    """Observation day from a daily ticker such as KXHIGHNY-26JUL04-B88.5; None for the series' few other markets."""
    try:
        return D.datetime.strptime(ticker.split("-")[1], "%y%b%d").date()
    except (ValueError, IndexError):
        return None


def wanted(d):
    return d is not None and any(a <= d <= b for a, b in PERIODS)


def snapshot_target(close_times, d):
    """24 h before the event's latest close. None if that close isn't on the morning after the observation day."""
    c = max(ts(x) for x in close_times)
    day = int(D.datetime(d.year, d.month, d.day, tzinfo=D.timezone.utc).timestamp()) + 86400
    return c - 86400 if day + 3 * 3600 <= c <= day + 12 * 3600 else None


def quote(candles, target):
    """Closing bid and ask of the last hourly candle ending at or before target. Both API tiers' field names."""
    k = [c for c in candles if c["end_period_ts"] <= target]
    if not k:
        return None
    k = max(k, key=lambda c: c["end_period_ts"])
    f = lambda side: (k.get(side) or {}).get("close_dollars", (k.get(side) or {}).get("close"))
    return (f("yes_bid"), f("yes_ask"), k["end_period_ts"])


def list_markets(path, series, extra):
    cur, out = None, []
    while True:
        q = {"series_ticker": series, "limit": 1000, **extra}
        if cur:
            q["cursor"] = cur
        r = get(path, q)
        out += r.get("markets", [])
        cur = r.get("cursor")
        if not cur or not r.get("markets"):
            return out


def main(out):
    os.makedirs(out, exist_ok=True)
    events, outcomes = {}, {}
    for c in CITIES:
        s = "KXHIGH" + c
        for tier, path, extra in (("historical", "/historical/markets", {}), ("live", "/markets", {"status": "settled"})):
            for m in list_markets(path, s, extra):
                d = obs_date(m["ticker"])
                if d is None:
                    print("not a daily market, ignored:", m["ticker"], flush=True)
                if not wanted(d):
                    continue
                e = events.setdefault(m["ticker"].rsplit("-", 1)[0], {"series": s, "date": str(d), "markets": {}})
                e["markets"].setdefault(m["ticker"], {"close": m["close_time"], "type": m["strike_type"], "tier": tier})
                outcomes[m["ticker"]] = m["result"]
        print(s, "events so far", len(events), flush=True)
    json.dump(outcomes, open(os.path.join(out, "outcomes.json"), "w"))
    fn = os.path.join(out, "snapshots.jsonl")
    done = {json.loads(l)["ticker"] for l in open(fn)} if os.path.exists(fn) else set()
    skipped, live, t0, n = 0, [], time.time(), 0
    with open(fn, "a") as f:
        def save(t, e, m, target, q):
            f.write(json.dumps({"ticker": t, "series": e["series"], "date": e["date"], "type": m["type"], "tier": m["tier"],
                                "target": target, "bid": q and q[0], "ask": q and q[1], "candle_end": q and q[2]}) + "\n")
            f.flush()
        for ev, e in events.items():
            target = snapshot_target([m["close"] for m in e["markets"].values()], dt(e["date"]))
            if target is None:
                skipped += 1
                print("skipped, unusual close:", ev, flush=True)
                continue
            for t, m in e["markets"].items():
                if t in done:
                    continue
                if m["tier"] == "live":
                    live.append((t, e, m, target))
                    continue
                r = get(f"/historical/markets/{t}/candlesticks", {"start_ts": target - 3 * 3600, "end_ts": target, "period_interval": 60})
                save(t, e, m, target, quote(r.get("candlesticks") or [], target))
                n += 1
                if n % 1000 == 0:
                    print(n, "historical strikes", round(time.time() - t0), "s", flush=True)
        groups = collections.defaultdict(list)
        for x in live:
            groups[x[3]].append(x)
        for target, xs in groups.items():
            for i in range(0, len(xs), 60):
                part = xs[i:i + 60]
                r = get("/markets/candlesticks", {"market_tickers": ",".join(x[0] for x in part), "start_ts": target - 3 * 3600,
                                                  "end_ts": target, "period_interval": 60})
                got = {m["market_ticker"]: m["candlesticks"] for m in r.get("markets", [])}
                for t, e, m, tg in part:
                    save(t, e, m, tg, quote(got.get(t) or [], tg))
    print("done: events", len(events), "skipped", skipped, "strikes", sum(len(e["markets"]) for e in events.values()), flush=True)


def dt(s):
    return D.date.fromisoformat(s)


if __name__ == "__main__":
    main(sys.argv[1])
