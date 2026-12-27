# Stage 3 one-shot run: pre-run note

Written 2026-12-26, before `analyze_stage3.py run` was executed and before any settlement, trade, quote, p_opt or P&L was looked at. The commit time is the record. Only counts were printed.

## Checks

- **Frozen files.** All five hashes in `analysis/FROZEN_stage3.md` match (`analyze_stage3.py` 50aa2f8f…, `analyze_stage2.py` 3e8dd8fa…, `pull_after_stage3.py` 8d223d43…, `pull_after.py` cddb55ce…, pre-registration 899b5bb5…).
- **Data.** Branch `stage3-data` at d4601e5d (last commit 2026-12-17 23:59:59 UTC): 8,052 live snapshots of 8,064 slots, 0 unreadable, 0 duplicates.
- **Coverage.** All 28 days count (21 needed). The weakest day is Nov 20 with 265 of 288 slots valid for both coins (231 needed).
- **Preflight.** 89,380 candidate rows (BTC 56,459, ETH 32,921) in 14,241 markets; 213 dropped for lack of a fair value; 125 dropped because they close on a day outside the window; 162 carry the row-sync flag (kept, deviation 1). 89,109 rows have a recorded order book. 39,959 BTC and 39,960 ETH one-minute index polls of 40,320 minutes.
- **Fees.** Kalshi's schedule still reads "effective July 7, 2026"; the recorded fee fields were `quadratic`, multiplier 1 on every run in the window.
- **Tests.** `tests/` 11 of 11 pass. `analysis/tests/` 64 of 65 passed. The failure, `test_guards_on_real_data`, asserted that a run is refused because the recording has not ended, which stopped being true on 2026-12-18. That one assertion now applies only before the end date, and the test passes. No analysis code changed.

## How the settlements and trades are pulled

With the frozen `pull_after_stage3.py`, called through `results/stage3/pull_stage3_run.py`, because Kalshi's rate limit makes the full pull take over three hours. Differences, none of which can change what the analysis reads: trade tapes only for the 14,241 markets that have candidate rows (T2 reads tapes for rows only); `/historical/trades` is not called, because Kalshi's published cutoff for it (2026-11-11) is before the window; 0.26 s between requests instead of 0.22 s. So `trade_tape.files` in the result counts at most 14,241 files.

## Decided now, before the result is seen

- This run is the stage 3 result. It is not repeated with other settings.
- The verdict is read exactly as the pre-registration's "How outcomes will be read" says. T1 decides; a T2 PASS alone justifies nothing. Deviation 2's tie-break applies.

## Added after the pull, still before the run (counts only)

- Pulled on a GitHub runner (Actions run 51938524544), 2026-12-26 11:07 to 13:14 UTC, because the address Claude's container uses had little of its Kalshi quota left.
- Settlements: 307,244 markets of 1,256 hourly events, 0 without a yes/no result, 0 historical-endpoint errors. `settlements.json` sha256 `cb5b3ecec33313b498088ee1d53c6902b7ef84113f3832c8bc904fa93c699f1b`.
- Trade tapes: 14,241 files (every market with a candidate row), 17,267,333 trades, 9 empty tapes, 0 truncated, 0 trades lacking a price, size or time. Archive `pull.tgz` sha256 `f9a7a5a8d8c8c7c57bbe1f881674457771f5e4ee04562396974479757efb4b29`.
