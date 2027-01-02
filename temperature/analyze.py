"""Frozen analysis for PREREGISTRATION_temperature.md.

  python analyze.py check DIR          coverage only; never opens outcomes.json
  python analyze.py run DIR OUT.json   the single test run; refuses if the coverage gate fails or OUT.json exists
"""
import collections, datetime as D, json, os, sys
import numpy as np

A, B = 0.1348660939621815, 1.2451168113962512   # kill test M, market-only fit on Jul-Aug 2026. Never refitted.
SPLIT = "2026-11-01"                            # later dates are the recent part
REPS, SEED = 10000, 20270101
MIN_QUOTED, MIN_CITY_DAYS = 0.95, 4500

fee = lambda q: 0.07 * q * (1 - q)
sig = lambda x: 1 / (1 + np.exp(-x))
logit = lambda p: np.log(p / (1 - p))


def load(d):
    return [json.loads(l) for l in open(os.path.join(d, "snapshots.jsonl"))]


def coverage(rows):
    quoted = [r for r in rows if r["bid"] is not None and r["ask"] is not None]
    two = [r for r in quoted if 0 < float(r["bid"]) <= float(r["ask"]) < 1]
    c = {"strikes": len(rows), "duplicates": len(rows) - len({r["ticker"] for r in rows}),
         "quoted_share": len(quoted) / max(len(rows), 1), "two_sided": len(two),
         "city_days": len({(r["series"], r["date"]) for r in quoted}), "dates": len({r["date"] for r in quoted}),
         "recent_dates": len({r["date"] for r in quoted if r["date"] > SPLIT}),
         "city_days_by_series": dict(collections.Counter(s for s, _ in {(r["series"], r["date"]) for r in quoted})),
         "median_spread": float(np.median([float(r["ask"]) - float(r["bid"]) for r in two])) if two else None}
    c["gate_ok"] = c["quoted_share"] >= MIN_QUOTED and c["city_days"] >= MIN_CITY_DAYS and c["duplicates"] == 0
    return c


def decide(bid, ask):
    """+1 buy YES at the ask, -1 buy NO at 1-bid, 0 no trade."""
    p = sig(A + B * logit(np.clip((bid + ask) / 2, 0.01, 0.99)))
    two = (bid > 0) & (ask < 1) & (bid <= ask)
    yes = two & (p - ask - fee(ask) > 0)
    no = two & ((1 - p) - (1 - bid) - fee(1 - bid) > 0) & ~yes
    return yes.astype(int) - no.astype(int)


def pnl(side, bid, ask, y, extra=0.0):
    return np.where(side > 0, y - ask - fee(ask), bid - y - fee(1 - bid)) - extra


def boot(v, g, reps=REPS):
    """Mean with a 95% percentile interval, resampling whole groups."""
    u, k = np.unique(g, return_inverse=True)
    n = len(u); rng = np.random.default_rng(SEED)
    s, c = np.bincount(k, v, n), np.bincount(k, minlength=n).astype(float)
    w = rng.multinomial(n, np.ones(n) / n, reps)
    o = (w @ s) / np.maximum(w @ c, 1)
    return {"mean": float(v.mean()), "lo": float(np.percentile(o, 2.5)), "hi": float(np.percentile(o, 97.5)),
            "se": float(o.std()), "trades": int(len(v)), "groups": int(n)}


def slope(p, y, g, reps=500):
    X = np.c_[np.ones(len(p)), logit(np.clip(p, 0.01, 0.99))]
    def fit(w):
        b = np.array([0.0, 1.0])
        for _ in range(40):
            q = sig(X @ b)
            b = b + np.linalg.solve((X * (w * q * (1 - q))[:, None]).T @ X + 1e-6 * np.eye(2), X.T @ (w * (y - q)))
        return b
    u, k = np.unique(g, return_inverse=True); rng = np.random.default_rng(SEED)
    o = np.array([fit(rng.multinomial(len(u), np.ones(len(u)) / len(u))[k].astype(float))[1] for _ in range(reps)])
    a, b = fit(np.ones(len(y)))
    return {"a": float(a), "b": float(b), "b_lo": float(np.percentile(o, 2.5)), "b_hi": float(np.percentile(o, 97.5))}


def analyse(rows, outcomes):
    rows = [r for r in rows if r["bid"] is not None and r["ask"] is not None]
    void = [r["ticker"] for r in rows if outcomes.get(r["ticker"]) not in ("yes", "no")]
    rows = [r for r in rows if outcomes.get(r["ticker"]) in ("yes", "no")]
    bid, ask = (np.array([float(r[k]) for r in rows]) for k in ("bid", "ask"))
    y = np.array([outcomes[r["ticker"]] == "yes" for r in rows], float)
    date = np.array([r["date"] for r in rows]); ser = np.array([r["series"] for r in rows])
    week = np.array(["%d-%02d" % D.date.fromisoformat(d).isocalendar()[:2] for d in date])
    wins = collections.Counter()
    for r, v in zip(rows, y):
        wins[r["ticker"].rsplit("-", 1)[0]] += v
    side = decide(bid, ask); t = side != 0; mid = (bid + ask) / 2; net = pnl(side, bid, ask, y)
    res = {"rows": len(rows), "void_or_missing_result": len(void), "events_without_exactly_one_yes": sum(v != 1 for v in wins.values()),
           "buy_yes": int((side > 0).sum()), "buy_no": int((side < 0).sum())}
    if not t.any():
        res["verdict"] = "KILL"; return res
    m = lambda q, v=net, g=date: boot(v[q], g[q]) if q.any() else None
    recent = t & (date > SPLIT)
    res["primary_by_date"] = m(t); res["primary_by_week"] = m(t, g=week); res["recent_part"] = m(recent)
    res["kills"] = {"K1_interval_includes_zero": bool(min(res["primary_by_date"]["lo"], res["primary_by_week"]["lo"]) <= 0),
                    "K2_recent_part_not_positive": bool(not recent.any() or res["recent_part"]["mean"] <= 0)}
    res["verdict"] = "KILL" if any(res["kills"].values()) else "PASS"
    two = (bid > 0) & (ask < 1)
    res["secondary"] = {
        "gross_at_mid": m(t, np.where(side > 0, y - mid, mid - y)), "older_part": m(t & (date <= SPLIT)),
        "one_cent_worse_price": m(t, net - 0.01), "spread_1c_or_less": m(t & (ask - bid < 0.0101)),
        "buy_no_only": m(side < 0), "buy_yes_only": m(side > 0),
        "calibration_slope_two_sided": slope(mid[two], y[two], date[two]),
        "original_4_cities": m(t & np.isin(ser, ["KXHIGHNY", "KXHIGHCHI", "KXHIGHMIA", "KXHIGHAUS"])),
        "other_16_cities": m(t & ~np.isin(ser, ["KXHIGHNY", "KXHIGHCHI", "KXHIGHMIA", "KXHIGHAUS"])),
        "by_city_mean_and_trades": {s: [float(net[t & (ser == s)].mean()), int((t & (ser == s)).sum())] for s in np.unique(ser[t])}}
    return res


if __name__ == "__main__":
    mode, d = sys.argv[1], sys.argv[2]
    rows = load(d); c = coverage(rows); print(json.dumps(c, indent=1))
    if mode == "run":
        out = sys.argv[3]
        if not c["gate_ok"]:
            sys.exit("coverage gate failed; outcomes not opened")
        if os.path.exists(out):
            sys.exit("already run once; not running again")
        res = {"coverage": c, **analyse(rows, json.load(open(os.path.join(d, "outcomes.json"))))}
        s = json.dumps(res, indent=1, default=float); open(out, "w").write(s); print(s)
