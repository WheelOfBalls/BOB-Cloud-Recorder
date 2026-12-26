# Stage 1 code, recovered and rerun

Stage 1 is the historical maker study in `docs/PREREGISTRATION_stage1.md` and `docs/RESULTS_stage1.md`. Its code lived only on a drive that failed in December 2026. This folder holds the original scripts, recovered on 2026-12-26 from the saved transcript of the session that wrote them, and a rerun on freshly downloaded data.

**This is a reproduction, not new evidence.** It uses the same events, the same rules and the same code as the original run, and it was done after stage 2 had killed the idea (`docs/RESULTS_stage2.md`). It changes no verdict.

| Path | What | Origin |
|---|---|---|
| `scripts/` | `kapi.py`, `pull_tape.py`, `analyze.py`, `explore_after_pass.py`, `reconcile_with_L.py` | Original text, replayed from the recorded file writes. The same replay gives byte-identical copies of the two stage 1 documents in `docs/`, which survived separately. |
| `J_scripts/` | `pull_trades.py`, `analyze2.py`: the 20-event study that stage 1 set out to replicate | Original text, as printed in the session. Blank lines at the end of the file may differ. |
| `original_outputs/` | Console output of the original runs on 2026-11-05 | Captured from the same transcript. The first line of each file was added. |
| `rebuild/pull_rebuild.py` | Downloads the inputs again | **New**, 2026-12-26 |
| `rebuild/outputs/` | Output of the original scripts on the new download | **New**, 2026-12-26 |

`reconcile_with_L.py` also needs the data of a separate kill test ("L"), which is lost and was not pulled again, so that one comparison was not rerun.

## Rerun it

Needs numpy. The download takes about 15 minutes and uses public, unauthenticated GETs only.

```
python3 -I stage1/rebuild/pull_rebuild.py _data/stage1
cd _data/stage1
python3 -I ../../stage1/scripts/analyze.py repro trades_J tape
python3 -I ../../stage1/scripts/analyze.py fresh trades_J tape
python3 -I ../../stage1/scripts/explore_after_pass.py tape markets_KXBTCD.json
python3 -I ../../stage1/J_scripts/analyze2.py trades_J
```

## Result of the rerun (2026-12-26)

| | Original run | Rerun |
|---|---|---|
| Fresh events, markets, prints | 104, 3,926, 3,418,468 | the same |
| C1, maker return on all prints | +1.75% [+0.92, +2.56] | the same |
| C2, maker return in the last hour | +1.69% [+0.68, +2.70] | the same |
| Exploratory breakdown (markouts, direction) | `original_outputs/explore_after_pass.txt` | the same, character for character |

Every line for the 104 fresh events matches, apart from floating-point rounding after about the tenth digit of the dollar totals. Every tape adds up to its market's lifetime volume.

**One difference, in J's 20 older events.** J's original download was missing one market, `KXBTCD-26SEP1517-T79249.99` (415 prints, 59,700 contracts, $966.56 of maker P&L). The likely cause is in `J_scripts/pull_trades.py`: a request that fails for good returns nothing, and the market is then saved as if it had no trades and marked as not truncated. With that market included, J's maker return is +1.56% instead of +1.55%, and the 124-event totals shift slightly. No fresh event is affected, so neither C1 nor C2 is.

