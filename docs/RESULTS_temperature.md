# Temperature price test: result

**KILL.** The rule earned +0.29¢ per contract after the fee and the spread, 95% interval −0.16¢ to +0.74¢. Both kill conditions were met, so the temperature idea ends here.

Rules: `temperature/PREREGISTRATION_temperature.md`, frozen in commit 32dc6652 on January 1, 2027, before the download. Run once on January 2, 2027. Raw output: `results/temperature/results.json`.

## Sample

5,739 city-days in 20 US cities over 425 dates, 34,434 strikes. 99.7% had quotes (95% required). The rule traded 19,096 times: 16,824 NO and 2,272 YES.

## Kill conditions

| Condition | Result | Outcome |
|---|---|---|
| K1: interval for net profit must stay above zero | By date +0.29¢ [−0.16, +0.74]; by week [−0.12, +0.69] | **Kill** |
| K2: November 2 to December 31 must be positive | −0.78¢ [−1.97, +0.40], 3,821 trades | **Kill** |

## What it shows

- **The caution in prices is real.** The calibration slope is 1.18 [1.14, 1.22], where 1.00 means no bias. Before costs the rule earned 1.69¢ [+1.23, +2.14] per contract.
- **Costs take most of it.** The fee and half the spread averaged 1.40¢.
- **An effect of 1¢ or more is ruled out on this sample.** The top of the interval is +0.74¢.
- **The older part alone was positive:** +0.56¢ [+0.07, +1.02] for July 2025 to June 2026. That is a secondary result. It can't rescue a kill, and the newest two months went the other way.
- At a price 1¢ worse, the rule loses 0.71¢ per contract.

## Departures and notes

1. **One code fix after the first attempt.** The first `run` computed the results, then crashed while saving them because of a number-format error. None of the profit figures had been printed or saved. Only the save line in `analyze.py` was changed, and the command was run again. The calculation is untouched and uses a fixed random seed.
2. **20 strikes in four events were left out** because Kalshi settled them at a partial value instead of yes or no.
3. **Independent check.** A separate plain-Python calculation gave the same trade count, mean profit and recent-part mean.
4. The pull workflow no longer starts on a push, so merging this doesn't repeat the download.

## Limits

It tests buying at the quoted price 24 hours before close, for daily highs in US cities. It does not test resting orders, other times of day or daily lows. Trade size at each quote is unknown.
