# Stage 3 result: INCONCLUSIVE

Run once on 2026-12-26 13:16 UTC with the frozen `analyze_stage3.py` (sha256 `50aa2f8f…3f68`, matches `analysis/FROZEN_stage3.md`). The pre-run note (`results/stage3/PRE_RUN_NOTE.md`, commit 9f52901) was pushed before the run. The raw output is `results/stage3/stage3_results.txt` and `.json`.

The test is complete: all 28 days count (21 needed), with 89,380 rows in 14,241 hourly BTC and ETH markets.

| Test | Estimate | One-sided 95% bounds (clustered by day) | Verdict |
|---|---|---|---|
| T1 (primary): taker, hedged P&L per contract | +0.46¢ (13,296 trades) | −0.17¢ to +1.08¢ | INCONCLUSIVE |
| T1, unhedged | −0.42¢ | −1.77¢ to +0.94¢ | (must be above 0 for a PASS) |
| T2 (secondary): maker, return per dollar | −0.53% (5,634 fills of 95,735 orders) | −3.34% to +2.28% | INCONCLUSIVE |

## What this means under the pre-registration

- **T1 is not a PASS.** The hedged lower bound is below 0 and the unhedged mean is negative. Both conditions fail, so nothing here justifies a paper test.
- **T1 is not a KILL either**, by a narrow margin: the upper bound is 1.08¢ and the KILL line is 1¢. The data can't rule out an edge of about 1¢ per contract. A true edge well above 1¢ is unlikely (the bound is one-sided 95%).
- **It is reported as it stands.** The rules say an inconclusive result is not extended and not re-run on the same data with other settings.
- No edge is validated. Everything here is simulated on public data, assuming the full touch is available with no delay, which is optimistic.

## Reference figures (never used to choose a verdict)

- **Expected against realised.** p_opt promised +5.16¢ per contract on the traded rows, and +0.46¢ (hedged) or −0.42¢ (unhedged) came back. Most of what the options anchor calls mispricing is not there.
- **Calibration** on each market's last row at least 5 minutes before close (14,205 markets): the Kalshi mid was more accurate than p_opt (Brier 0.0548 against 0.0595, log loss 0.219 against 0.231). The script does not test the difference. In stage 2, p_opt was slightly the better of the two.
- **By coin:** BTC +0.40¢ [−0.23, +1.03], ETH +0.55¢ [−0.26, +1.35], hedged.
- **Entry threshold:** hedged +0.07¢ at τ = 0 and +0.90¢ [+0.25, +1.56] at τ = 2¢. The latter's unhedged figure is −0.09¢.
- **Stale quotes:** hedged +2.85¢ [+1.13, +4.57] on 3,490 trades just after an index move, −0.40¢ [−0.87, +0.07] on the other 9,806. Whatever positive hedged P&L there is comes from trades made just after a move, which are the quotes a real order is least likely to get.
- **By minutes to close,** hedged / unhedged: 30 to 60 min +0.08¢ / −0.29¢ (12,420 trades); 15 to 30 min +6.54¢ / −6.16¢ (636); 2 to 15 min +3.95¢ / +8.52¢ (240).
- Whole-cent fee rounding: +0.16¢. Row-sync rule as first registered (deviation 1): +0.46¢, so that deviation did not matter. Hedge on 5-minute snapshots: +0.43¢.

Several of these splits have intervals above zero. There are many splits, none is adjusted for that, and none is a gate. They are not support for the idea.

## Checks on the result

- **Recomputed separately.** `results/stage3/posthoc_check.py` (written after the result) uses the frozen script only to load rows and index polls, and has its own trade rule, fee, hedge and interval code. It gives the same T1 figures: 13,296 trades, +0.46¢ hedged, −0.42¢ unhedged.
- **The 15 to 30 minute split,** where hedged and unhedged have opposite signs, looked like a possible bug. The gap comes from the index moving against those trades, and three days (Nov 27, Dec 4, Dec 5) account for about 78% of it. It is a small group dominated by a few large moves.
- **Data:** 307,244 markets settled, 0 without a result. 17,267,333 trades, all parsed, no tape truncated. No trade lacked a hedge path and no maker order lacked a tape.
- **Limits:** one four-week market regime, and BTC and ETH move together.
- **Raw pull:** settlements and trade tapes (455 MB) are not in the repository. Their sha256 values are in the pre-run note. Copies: the `stage3-pull` artifact of Actions run 51938524544 (kept 90 days) and `stage3_final/pull.tgz` in the project files.

## After the result

- **2026-12-27: idea stopped.** Mattias agreed to stop the options-anchor idea after this result and stage 2's KILL. The `stage2-recorder` and `stage3-recorder` workflows were disabled; the recorded data and its branches are kept.
- The test guard described in the pre-run note was replaced on merge by the version from PR #23, which pins the clock and so still tests the refusal. No analysis code changed.
