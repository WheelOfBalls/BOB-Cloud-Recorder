#!/usr/bin/env python3
"""Post-hoc check of the stage 3 result (written after the result was seen; never changes a verdict).
 A. Recomputes T1 without the frozen script's trade, fee, hedge and interval code, to look for a bug.
 B. Splits the hedge term by time since the trade, to see where hedged and unhedged P&L part ways.

  python3 posthoc_check.py <repo>/analysis <stage3-data>/data <settlements.json>
"""
import sys, json, math, collections, bisect
sys.path.insert(0, sys.argv[1])
import analyze_stage3 as a3  # noqa: E402  (snapshot loading, rows and polls only)

snaps, _, _ = a3.load_snapshots(sys.argv[2])
rows = a3.all_rows(snaps, a3.coverage(snaps, a3.iso_ts(a3.START_UTC), a3.iso_ts(a3.END_UTC)))[0]
polls = a3.load_polls(sys.argv[2])
res = {k: v["result"] for k, v in json.load(open(sys.argv[3]))["markets"].items()}
T95 = 1.70329  # Student t, 27 df, one-sided 95%

first = {}
for r in sorted(rows, key=lambda r: r["t"]):
    if r["ticker"] in first:
        continue
    f = lambda q: math.ceil(round(700 * q * (1 - q), 6)) / 10000
    ya, na = r["ask"], 1 - r["bid"]
    ey, en = r["p"] - ya - f(ya), (1 - r["p"]) - na - f(na)
    if max(ey, en) > 0.01:
        yes = ey >= en
        q = ya if yes else na
        first[r["ticker"]] = dict(r, yes=yes, unh=float((res[r["ticker"]] == "yes") == yes) - q - f(q))


def digital(S, K, w):       # P(S_T > K), lognormal with total variance w
    return 0.5 * math.erfc(-((math.log(S / K) - w / 2) / math.sqrt(w)) / math.sqrt(2))


BINS = ((0, 1), (1, 2), (2, 5), (5, 15), (15, 61))   # minutes since the trade, by the start of each hedge step
for r in first.values():
    g = polls[r["coin"]]
    j = bisect.bisect_left(g, (r["t_after"] - 120,))
    pts = [(r["t_after"], r["i_after"])]
    while j < len(g) and g[j][0] <= r["close"]:
        if g[j][1] >= r["t_after"]:
            pts.append((g[j][0], g[j][2]))
        j += 1
    sgn = 1 if r["yes"] == r["above"] else -1
    h = [0.0] * len(BINS)
    for (t, S), (_, S2) in zip(pts, pts[1:]):
        w = r["wk"] * max(r["close"] - t, 0) / (r["close"] - r["t_now"])
        if w > 0:
            d = S * 1e-6           # delta by finite difference
            m = max(0.0, (t - r["t_after"]) / 60)
            b = next(k for k, (lo, hi) in enumerate(BINS) if lo <= m < hi)
            h[b] += sgn * (digital(S + d, r["K"], w) - digital(S - d, r["K"], w)) / (2 * d) * (S2 - S)
    r["h"], r["hed"] = h, r["unh"] - sum(h)


def ci(xs, fn):
    D = collections.defaultdict(lambda: [0.0, 0])
    for x in xs:
        D[x["day"]][0] += fn(x); D[x["day"]][1] += 1
    n = sum(v[1] for v in D.values()); mu = sum(v[0] for v in D.values()) / n; k = len(D)
    se = math.sqrt(k / (k - 1) * sum((s - mu * m) ** 2 for s, m in D.values())) / n
    return f"{mu*100:+6.2f}c [{(mu-T95*se)*100:+.2f}, {(mu+T95*se)*100:+.2f}]"


tr = list(first.values())
print("A. trades", len(tr), "hedged", ci(tr, lambda x: x["hed"]), "unhedged", ci(tr, lambda x: x["unh"]))
print("B. hedge term (index move x delta, + = index moved the trade's way); hedged = unhedged - hedge term")
for lab, sel in (("all", tr), ("30-60 min", [x for x in tr if x["mins"] >= 30]),
                 ("15-30 min", [x for x in tr if 15 <= x["mins"] < 30]), ("2-15 min", [x for x in tr if x["mins"] < 15])):
    print(f"{lab}: n {len(sel)}, total {ci(sel, lambda x: sum(x['h']))}")
    for k, (lo, hi) in enumerate(BINS):
        print(f"     {lo}-{hi} min after the trade: {ci(sel, lambda x: x['h'][k])}")
print("days in the 15-30 min group with the largest |hedge term| sums (cents):")
g = collections.defaultdict(float)
for x in tr:
    if 15 <= x["mins"] < 30:
        g[x["day"]] += sum(x["h"]) * 100
print(sorted(((round(v), k) for k, v in g.items()), key=lambda z: -abs(z[0]))[:6])
