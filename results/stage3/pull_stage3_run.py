#!/usr/bin/env python3
"""How the stage 3 settlements and trade tapes were pulled on 2026-12-26. Runs the FROZEN pull_after_stage3.main(),
with three request-saving changes made before any outcome was opened. None can change what analyze_stage3.py reads:
 1. trade tapes only for markets that have at least one candidate row (T2 reads tapes for rows only);
 2. /historical/trades is not called: Kalshi's published cutoff (GET /historical/cutoff, trades_created_ts) must be
    before the live window starts, so that endpoint holds none of these trades. Checked here, else refuses;
 3. 0.26 s between requests instead of 0.22 s, to stay under the API's limit of about 4 requests a second.

  python3 pull_stage3_run.py <repo>/analysis <stage3-data checkout>/data <out>
"""
import sys, time
sys.path.insert(0, sys.argv[1])
import pull_after_stage3 as P  # noqa: E402
a3, data, out = P.a3, sys.argv[2], sys.argv[3]

events, quoted, modes = P.seen(data)
snaps, _, _ = a3.load_snapshots(data)
days = a3.coverage(snaps, a3.iso_ts(a3.START_UTC), a3.iso_ts(a3.END_UTC))
row_markets = {r["ticker"] for r in a3.all_rows(snaps, days)[0]}
del snaps
assert row_markets <= quoted
real_get = P.pa.get
cut = real_get("/historical/cutoff")["trades_created_ts"]
if a3.iso_ts(cut) >= a3.iso_ts(a3.START_UTC):
    raise SystemExit(f"refusing: trades cutoff {cut} is inside the window, /historical/trades is needed")
print("trades cutoff", cut, "; markets quoted", len(quoted), "with rows", len(row_markets), flush=True)


def get(path, params=None):
    return {} if path == "/historical/trades" else real_get(path, params, min_gap=0.26)


P.pa.get = get
P.seen = lambda _: (events, row_markets, modes)
sys.argv = ["pull_after_stage3.py", "--data", data, "--out", out]
for attempt in range(10):        # tapes already on disk are kept, so a later attempt resumes
    try:
        P.main()
        break
    except SystemExit as e:
        print("attempt", attempt, "stopped:", e, flush=True)
        time.sleep(60)
else:
    raise SystemExit("gave up after 10 attempts")
