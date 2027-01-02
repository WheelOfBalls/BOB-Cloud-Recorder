# BOB

BOB is a staged, pre-registered test of whether Kalshi's crypto price contracts are mispriced against a fair value taken from Deribit options, by enough to beat fees and the spread. Research only: public read-only Kalshi and Deribit data, no account, no keys, no orders, no money.

| Stage | What | Dates (UTC) | Where |
|---|---|---|---|
| 1 | Historical maker tape study. Passed. Code recovered and rerun in December 2026 after the original drive failed. | done | `stage1/`, `docs/PREREGISTRATION_stage1.md`, `docs/RESULTS_stage1.md` |
| 2 | 5-minute snapshots of the daily 5pm Bitcoin contracts and the Deribit chain, from the Windows computer and from GitHub Actions; tests S1 to S3 | recording 2026-11-05 to 2026-11-19 15:25; one-shot run after that | `stage2/`, `analysis/`, `docs/PREREGISTRATION_stage2.md` |
| 3 | Hourly Bitcoin and Ether contracts with a delta hedge; tests T1 and T2 | live 2026-11-20 00:00 to 2026-12-18 00:00; one-shot run after that | `stage3/`, `analysis/analyze_stage3.py`, `docs/stage3/` |
| Temperature | One-shot test of whether daily high-temperature prices are too cautious. Killed. | run 2027-01-02 | `temperature/`, `docs/RESULTS_temperature.md` |

Each pre-registration changes only through its deviations log, and the frozen analysis files are hashed in `analysis/FROZEN_stage2.md` and `analysis/FROZEN_stage3.md` (checked by `tests/test_frozen.py`). `docs/REVIEW.md` is a whole-repository review from 2026-11-17. The stage 2 run checklist is `analysis/RUN_CHECKLIST_stage2.md`.

The rest of this page is about the stage 2 cloud recorder. The stage 3 recorder is described in `stage3/README.md`.

# Stage 2 cloud recorder

A second copy of the BOB crypto stage 2 recorder that runs in GitHub Actions, so snapshots keep coming when the Windows computer is asleep, offline or out of memory. The Windows task keeps running too. Research only: public read-only Kalshi and Deribit endpoints, no account, no keys, no orders.

## How it runs

- `.github/workflows/stage2-recorder.yml`: each run queues its own successor as soon as it starts, and that successor waits in the concurrency group until the current run ends. Only one run records at a time; one more waits. The cron (`:11`, `:31`, `:51`) is only a backup, because GitHub fired it just a few times a day here.
- Each run calls `stage2/cloud_loop.py`, which takes one snapshot per 5-minute slot at the Windows task's phase (`hh:m3:02` UTC) for about 5 h 40 min, then exits. The queued run takes over within a minute or so.
- Every snapshot is committed and pushed to the `stage2-data` branch under `data/YYYY-MM-DD/HHMMSS.json.gz`, the same layout as the local `data/` folder.
- Recording stops at `stage2/end_utc.txt` (2026-11-19 15:25 UTC). After that, runs exit at once. Disable the workflow in the Actions tab when done.

## Timing is recorded, not assumed

GitHub's scheduled runs can start late or be skipped. Nothing is filled in afterwards:

- each snapshot holds its real start time (`utc`) and per-request `t0`/`t1`, as before, plus a `source` block (`host`, `run_id`, `event`, `slot_target`);
- `data/cloud_loop.csv` logs every run start and end and, for every slot, the target time, how late the run started (s), how long it took (s), the exit code and whether the push worked.

## Differences from the Windows recorder

`stage2/record_snapshot.py` is the Windows script with two changes: `BOB_DATA_DIR` can move the data folder, and each snapshot gets the `source` block above. What is fetched and how is unchanged.

## Check coverage

`stage2/status.py` reports coverage on the merged series that deviation 4 in `PREREGISTRATION.md` fixes: for each 5-minute slot, the local snapshot if it is valid, otherwise the first valid cloud snapshot in that slot. That merged series is what the 80% rule uses. Local-only and cloud-only coverage are printed next to it for reference only.

```bash
python3 -I stage2/status.py --fetch-cloud              # clone or update stage2-data into stage2/cloud_data/, then merge with stage2/data/
python3 -I stage2/status.py --cloud ../stage2-data     # or merge with a checkout you already have
python3 -I stage2/status.py                            # local data/ only, exactly as before
```

On the Windows computer, copy `stage2/status.py` next to the local recorder and run it there; `--fetch-cloud` needs `git` on the PATH. The detailed sections describe the merged series; `--source local` or `--source cloud` switches them to one recorder without changing which series the rule uses. The "Sources compared" section at the end gives, for each series, valid slots, the longest gap, any gaps over 6 hours (one such gap inside an event's 30 h window is enough to fail it; under deviation 6 a valid snapshot counts even before Kalshi lists the event, so an event can lose up to 72 slots), and the valid-slot count for each 5pm event.

## Checks

- `stage2-check.yml` runs on every pull request (or by hand): it takes one real snapshot on a GitHub runner, pushes nothing, and fails if Kalshi or Deribit did not answer.
- `status-tests.yml` runs the `status.py` unit tests (`python3 -m unittest discover -s tests`) on synthetic recordings.
- After merging, Actions tab → stage2-recorder → Run workflow with `max_minutes` = 12 starts recording at once instead of waiting for the cron. Then check `stage2-data` for snapshots with an empty `errors` list.

## Minutes

Recording nonstop for 14 days uses about 20,000 runner minutes. That is free only while the repo is public. A private repo gets 2,000 free minutes a month.

## Analysis

`analysis/` holds the pre-registered stage 2 analysis (S1, S2, S3, with the deviation 4 merge of local and cloud snapshots), the script that pulls settlements and trades after recording ends, and tests on synthetic fixtures. `docs/` holds verbatim copies of the stage 1 and stage 2 pre-registrations and the stage 1 results. See `analysis/README.md` and, for every reading of the rules, `analysis/NOTES.md`. `analysis-tests.yml` runs the tests on pull requests that touch `analysis/`.
