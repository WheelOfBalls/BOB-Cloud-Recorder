# EXPLORATORY, run after the kill test. Not part of the verdict; asks what the maker return is made of.
# 1. Markouts: how much of the maker's profit exists minutes after the fill, and how much only appears by settlement.
# 2. Direction: is the return just exposure to Bitcoin's daily move?
import sys, os, json, gzip, numpy as np
D, gfile = sys.argv[1], sys.argv[2]
rng = np.random.default_rng(5); B = 2000
sel = json.load(open(os.path.join(D, "_selected_markets.json")))
ev_ids = {}; HOR = (60, 300, 1800)
cols = {k: [] for k in ("ev", "c", "pm", "settle", "h", "ty") + tuple(f"m{x}" for x in HOR)}
for m in sel:
    tr = json.load(gzip.open(os.path.join(D, m["ticker"] + ".json.gz"), "rt"))["trades"]
    if not tr: continue
    t = np.array([x["created_time"][:23] for x in tr], dtype="datetime64[ms]").astype("int64") / 1000.0
    o = np.argsort(t, kind="stable"); t = t[o]
    py = np.array([float(x["yes_price_dollars"]) for x in tr])[o]; c = np.array([float(x["count_fp"]) for x in tr])[o]
    ty = np.array([x["taker_side"] == "yes" for x in tr])[o]
    ok = (py > 0) & (py < 1) & (c > 0); t, py, c, ty = t[ok], py[ok], c[ok], ty[ok]
    if not len(t): continue
    y = 1.0 if m["result"] == "yes" else 0.0
    close = np.datetime64(m["close_time"][:19]).astype("datetime64[ms]").astype("int64") / 1000.0
    s = np.where(ty, -1.0, 1.0)  # maker is short YES when the taker bought YES
    n = len(t); e = ev_ids.setdefault(m["event_ticker"], len(ev_ids))
    cols["ev"].append(np.full(n, e)); cols["c"].append(c); cols["pm"].append(np.where(ty, 1 - py, py)); cols["settle"].append(s * (y - py))
    cols["h"].append((close - t) / 3600); cols["ty"].append(ty.astype(float))
    for H in HOR:
        j = np.searchsorted(t, t + H, side="right") - 1
        later = j > np.arange(n)  # needs a later print inside the horizon
        cols[f"m{H}"].append(np.where(later, s * (py[j] - py), np.nan))
A = {k: np.concatenate(v) for k, v in cols.items()}; ev = A["ev"].astype(int); nE = len(ev_ids); c = A["c"]
W = np.array([np.bincount(rng.integers(0, nE, nE), minlength=nE) for _ in range(B)], dtype=float)
def cents(v, mask):
    m = mask & ~np.isnan(v); a = np.bincount(ev[m], weights=(np.nan_to_num(v) * c)[m], minlength=nE); b = np.bincount(ev[m], weights=c[m], minlength=nE)
    bs = (W @ a) / (W @ b); return f"{100*a.sum()/b.sum():+.3f}c [{100*np.percentile(bs,2.5):+.3f}, {100*np.percentile(bs,97.5):+.3f}] (coverage {c[m].sum()/c[mask].sum():.0%})"
print("All makers, cents per contract, contract-weighted, 104 fresh events")
for lab, mask in (("all prints", np.ones(len(c), bool)), ("last hour", (A["h"] > 0) & (A["h"] <= 1)), ("over 1h", A["h"] > 1)):
    print(lab); print("  held to settlement", cents(A["settle"], mask))
    for H in HOR:
        print(f"  markout {H//60} min", cents(A[f"m{H}"], mask));
    both = mask & ~np.isnan(A["m300"])
    print("  on 5-min sample: settlement", cents(A["settle"], both), "| after 5 min to settlement", cents(A["settle"] - A["m300"], both))
for lab, mask in (("taker bought YES", A["ty"] == 1), ("taker bought NO", A["ty"] == 0)):
    print(lab, "contract share %.1f%%" % (100 * c[mask].sum() / c.sum()), "maker held to settlement", cents(A["settle"], mask))
# direction: event maker return against Bitcoin's close-to-close move
g = json.load(open(gfile)); ms = g if isinstance(g, list) else g["markets"]
px = {}
for m in ms:
    if m["event_ticker"].endswith("17") and m.get("expiration_value"): px[m["close_time"][:10]] = (float(m["expiration_value"]), m["event_ticker"])
days = sorted(px); prev = {px[b][1]: np.log(px[b][0] / px[a][0]) for a, b in zip(days, days[1:])}
inv = {v: k for k, v in ev_ids.items()}
num = np.bincount(ev, weights=A["settle"] * c, minlength=nE); den = np.bincount(ev, weights=A["pm"] * c, minlength=nE)
idx = [i for i in range(nE) if inv[i] in prev]
r = num[idx] / den[idx]; x = np.array([prev[inv[i]] for i in idx]); w = den[idx] / den[idx].mean()
def wls(r, x, w):
    X = np.c_[np.ones_like(x), x]; return np.linalg.solve((X * w[:, None]).T @ X, (X * w[:, None]).T @ r)
b = wls(r, x, w); bs = []
for _ in range(B):
    i = rng.integers(0, len(r), len(r)); bs.append(wls(r[i], x[i], w[i]))
bs = np.array(bs)
print(f"\nDirection, {len(r)} events: intercept {100*b[0]:+.2f}% [{100*np.percentile(bs[:,0],2.5):+.2f}, {100*np.percentile(bs[:,0],97.5):+.2f}]; beta to daily BTC log return {b[1]:+.2f} [{np.percentile(bs[:,1],2.5):+.2f}, {np.percentile(bs[:,1],97.5):+.2f}]")
print(f"mean daily BTC log return {100*x.mean():+.3f}%, sd {100*x.std():.2f}%, corr(r,x) {np.corrcoef(r,x)[0,1]:+.2f}; BTC start {px[days[0]][0]:,.0f} end {px[days[-1]][0]:,.0f}")
print("down days maker return %.2f%% (n=%d), up days %.2f%% (n=%d)" % (100*(r[x<0]*w[x<0]).sum()/w[x<0].sum(), (x<0).sum(), 100*(r[x>=0]*w[x>=0]).sum()/w[x>=0].sum(), (x>=0).sum()))
