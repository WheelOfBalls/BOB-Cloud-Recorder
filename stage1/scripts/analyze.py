# Maker-return replication of J's KXBTCD tape study. `repro` uses J's 20 events; `fresh` is the one-shot kill test.
import sys, os, json, gzip, numpy as np
mode, jdir, ndir = sys.argv[1], sys.argv[2], sys.argv[3]
B = 2000; rng = np.random.default_rng(20261105)
def load(dirs):
    E, PY, C, TY, Y, H, MO = [], [], [], [], [], [], []; evmap = {}; nm = trunc = 0
    for D in dirs:
        for m in json.load(open(os.path.join(D, "_selected_markets.json"))):
            fn = os.path.join(D, m["ticker"] + ".json.gz")
            if not os.path.exists(fn): continue
            d = json.load(gzip.open(fn, "rt")); nm += 1; trunc += d["truncated"]; tr = d["trades"]
            if not tr: continue
            e = evmap.setdefault(m["event_ticker"], len(evmap)); close = np.datetime64(m["close_time"][:19])
            t = np.array([x["created_time"][:19] for x in tr], dtype="datetime64[s]")
            H.append((close - t).astype(float) / 3600)
            PY.append(np.array([float(x["yes_price_dollars"]) for x in tr])); C.append(np.array([float(x["count_fp"]) for x in tr]))
            TY.append(np.array([x["taker_side"] == "yes" for x in tr], dtype=float)); n = len(tr)
            Y.append(np.full(n, 1.0 if m["result"] == "yes" else 0.0)); E.append(np.full(n, e)); MO.append(np.full(n, int(m["close_time"][5:7])))
    py, c, ty, y, ev, h, mo = (np.concatenate(x) for x in (PY, C, TY, Y, E, H, MO)); ev = ev.astype(int)
    ok = (c > 0) & (py > 0) & (py < 1)
    return dict(py=py[ok], c=c[ok], ty=ty[ok], y=y[ok], ev=ev[ok], h=h[ok], mo=mo[ok], n=len(evmap), names=list(evmap), markets=nm, trunc=trunc)
def report(d, label):
    py, c, ty, y, ev, h, mo, nE = d["py"], d["c"], d["ty"], d["y"], d["ev"], d["h"], d["mo"], d["n"]
    pt = np.where(ty == 1, py, 1 - py); pm = 1 - pt; win = np.where(ty == 1, y, 1 - y)
    g = win - pt; net_m = -g; net_t = g - 0.07 * pt * (1 - pt)
    W = np.array([np.bincount(rng.integers(0, nE, nE), minlength=nE) for _ in range(B)], dtype=float)
    def r(num, den, mask):
        a = np.bincount(ev, weights=num * c * mask, minlength=nE); b = np.bincount(ev, weights=den * c * mask, minlength=nE)
        bs = (W @ a) / np.maximum(W @ b, 1e-9)
        return dict(est=float(a.sum() / max(b.sum(), 1e-9)), lo=float(np.percentile(bs, 2.5)), hi=float(np.percentile(bs, 97.5)), contracts=float((c * mask).sum()), events=int((b > 0).sum()))
    one = np.ones(len(c)); mid = ((pt > 0.0101) & (pt < 0.9899)) * 1.0
    pos = h > 0
    res = {"events": nE, "markets": d["markets"], "truncated_markets": int(d["trunc"]), "prints": len(c), "contracts": float(c.sum())}
    res["maker_all"] = r(net_m, pm, one); res["maker_last_hour"] = r(net_m, pm, ((h <= 1) & pos) * 1.0)
    res["maker_excl_1c_99c"] = r(net_m, pm, mid); res["maker_buy_ge_50c"] = r(net_m, pm, (pm >= .5) * 1.0)
    res["maker_last_hour_excl_1c_99c"] = r(net_m, pm, mid * ((h <= 1) & pos))
    res["maker_1_6h"] = r(net_m, pm, ((h > 1) & (h <= 6)) * 1.0); res["maker_gt_6h"] = r(net_m, pm, (h > 6) * 1.0)
    res["taker_net"] = r(net_t, pt, one)
    for m in sorted(set(mo.astype(int))): res[f"maker_month_{m:02d}"] = r(net_m, pm, (mo == m) * 1.0)
    pe = np.bincount(ev, weights=net_m * c, minlength=nE); tot = pe.sum(); s = np.sort(pe)[::-1]
    res["pnl"] = {"total": float(tot), "top3": float(s[:3].sum()), "top5": float(s[:5].sum()), "events_positive": int((pe > 0).sum()), "total_excl_top3": float(tot - s[:3].sum())}
    print("==", label)
    for k, v in res.items():
        print(k, f"{v['est']*100:+.2f}% [{v['lo']*100:+.2f}, {v['hi']*100:+.2f}] contracts {v['contracts']:,.0f} events {v['events']}" if isinstance(v, dict) and "est" in v else v)
    return res
if mode == "repro":
    res = report(load([jdir]), "J's 20 events (code check)")
    json.dump(res, open(os.path.join(ndir, "..", "repro_results.json"), "w"), indent=1)
else:
    res = report(load([ndir]), "FRESH events: the kill test")
    json.dump(res, open(os.path.join(ndir, "..", "fresh_results.json"), "w"), indent=1)
    k1 = res["maker_all"]["lo"] <= 0; k2 = res["maker_last_hour"]["lo"] <= 0
    print("C1 kill:", bool(k1), "| C2 kill:", bool(k2))
    allr = report(load([jdir, ndir]), "All events (secondary)")
    json.dump(allr, open(os.path.join(ndir, "..", "all_results.json"), "w"), indent=1)
