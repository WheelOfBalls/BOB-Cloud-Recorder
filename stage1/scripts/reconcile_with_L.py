# Why did L show a negative 70-94c maker rule on KXBTCD+KXETHD while the full 5pm tape is positive?
import json, gzip, glob, os, numpy as np, collections
rng = np.random.default_rng(9)
meta = json.load(open("../L_kill_test/data/meta.json"))["markets"]
R = []
for fn in sorted(glob.glob("../L_kill_test/data/windows/w*.json.gz")):
    w = json.load(gzip.open(fn, "rt"))
    for tk, ct, yp, cnt, side in w["trades"]:
        if not tk.startswith(("KXBTCD-", "KXETHD-")): continue
        m = meta.get(tk)
        if not m or m.get("result") not in ("yes", "no") or float(m.get("volume_fp") or 0) < 1000: continue
        if not ("2026-07-01" <= m["close_time"][:10] <= "2026-10-31"): continue
        py = float(yp); c = float(cnt); pt = py if side == "yes" else 1 - py; pm = 1 - pt
        if not (.70 - 1e-9 <= pm <= .94 + 1e-9): continue
        win = (m["result"] == "yes") == (side == "yes")
        e = m["event_ticker"]; five = e.endswith("17"); w_ = c / w["pi"]
        R.append((e, tk[:6], five, (float(not win) - pm) * w_, pm * w_, w["month"]))
def show(lab, rows):
    if not rows: print(lab, "none"); return
    evs = sorted({r[0] for r in rows}); ix = {e: i for i, e in enumerate(evs)}; k = np.array([ix[r[0]] for r in rows])
    a = np.bincount(k, weights=[r[3] for r in rows]); b = np.bincount(k, weights=[r[4] for r in rows]); n = len(evs); o = []
    for _ in range(2000):
        q = np.bincount(rng.integers(0, n, n), minlength=n); o.append(q @ a / (q @ b))
    print(f"{lab}: {100*a.sum()/b.sum():+.2f}% [{np.percentile(o,2.5)*100:+.2f}, {np.percentile(o,97.5)*100:+.2f}] prints {len(rows):,} events {n}")
print("L sample, 70-94c rule, closes Jul-Oct 2026")
show("all (as in L)", R)
for s in ("KXBTCD", "KXETHD"):
    show(f"{s} all", [r for r in R if r[1] == s]); show(f"{s} 5pm events", [r for r in R if r[1] == s and r[2]]); show(f"{s} other hours", [r for r in R if r[1] == s and not r[2]])
print("\nFull 5pm KXBTCD tape, same rule, all 124 events")
num = collections.Counter(); den = collections.Counter()
for D in ("data/tape", "../J_structural_downloads/trades_KXBTCD"):
    for m in json.load(open(D + "/_selected_markets.json")):
        if not ("2026-07-01" <= m["close_time"][:10] <= "2026-10-31"): continue
        tr = json.load(gzip.open(f"{D}/{m['ticker']}.json.gz", "rt"))["trades"]
        if not tr: continue
        py = np.array([float(x["yes_price_dollars"]) for x in tr]); c = np.array([float(x["count_fp"]) for x in tr]); ty = np.array([x["taker_side"] == "yes" for x in tr])
        pm = np.where(ty, 1 - py, py); yes = m["result"] == "yes"; mw = np.where(ty, not yes, yes).astype(float)
        k = (pm >= .70 - 1e-9) & (pm <= .94 + 1e-9)
        num[m["event_ticker"]] += float(((mw - pm) * c)[k].sum()); den[m["event_ticker"]] += float((pm * c)[k].sum())
e = sorted(den); a = np.array([num[x] for x in e]); b = np.array([den[x] for x in e]); n = len(e); o = []
for _ in range(2000):
    q = np.bincount(rng.integers(0, n, n), minlength=n); o.append(q @ a / (q @ b))
print(f"full tape 5pm: {100*a.sum()/b.sum():+.2f}% [{np.percentile(o,2.5)*100:+.2f}, {np.percentile(o,97.5)*100:+.2f}] events {n}")
