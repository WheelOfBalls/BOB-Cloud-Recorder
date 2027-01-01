# Temperature price test: pre-registration

Written January 1, 2027, before any price or settlement in the sample below was downloaded for this rule. Mattias chose to run this test on January 1, 2027. Research only: no account, no orders, no real money.

## Question

Are Kalshi's daily high-temperature prices too cautious about 24 hours before close, by enough to profit after the fee and the spread?

## Sample

- **Markets:** KXHIGH series for 20 US cities (list in `pull.py`), every strike.
- **Dates (observation day):** July 1, 2025 to June 30, 2026, and November 2 to December 31, 2026.
- **Excluded:** July 1 to November 1, 2026. That period produced the rule and the exploratory checks.
- **Snapshot:** closing bid and ask of the last hourly candle ending at or before 24 hours before the event's close, looking back at most 3 hours. Events whose close isn't between 03:00 and 12:00 UTC on the next day are skipped and counted.

## Rule

From kill test M (`market_only_params`, fitted on July and August 2026 in four cities). Nothing is refitted.

- p = logistic(0.1348660939621815 + 1.2451168113962512 × logit(mid)), with mid clipped to 0.01 to 0.99.
- Fee per contract f(q) = 0.07·q·(1 − q), unrounded.
- With a bid above 0 and an ask below 1, buy YES at the ask if p − ask − f(ask) > 0. Otherwise buy NO at 1 − bid if (1 − p) − (1 − bid) − f(1 − bid) > 0.
- One contract per trade, held to settlement.

## Verdict

Either condition kills the idea:

- **K1:** the 95% interval for mean net profit per contract includes zero or less. It is computed twice, resampling whole dates and whole ISO weeks (10,000 draws, fixed seed). Both lower ends must be above zero.
- **K2:** mean net profit in the November 2 to December 31 part is zero or less.

A pass permits a proposal for paper trading. It is not a validated edge.

## Running it

1. `pull.py` runs once on a GitHub runner. It stores settlements in a separate file and prints none of them.
2. `analyze.py check` reads prices only. The run needs quotes for at least 95% of listed strikes, at least 4,500 city-days, and no duplicates. If that fails, the download is fixed first, with settlements still unopened.
3. `analyze.py run` is run once. A kill ends the temperature idea. The secondary results in the script are reported but can't rescue a kill.

## Expected power

Exploratory data suggests a standard error near 0.25¢, so an effect of about 0.7¢ is detectable. If cities move together more than they did there, that rises to about 1¢.

## What was already known

- The rule earned +1.33¢ [−0.94, +3.44] in four cities in September and October 2026, and −0.21¢ [−1.95, +1.54] in ten other cities in July to October 2026. Claude expects a kill.
- Kill test L sampled a small share of KXHIGH trades from May 2025 to June 2026 for a different rule (price-setters at 70 to 94¢: +2.26% [−1.00, +5.33]). So the older part is unseen for this rule, not wholly unexamined.
- Published work covers parts of these dates, mostly on Polymarket, with mixed results.
- On December 28, 2026, event dates were listed for these series, and quotes for December 29 markets were viewed. No settlements were read.

## Limits known in advance

- The fee is today's standard rate, applied to all dates.
- Candles give the best bid and ask but not the size. Typical size seen on December 28 was about 25 contracts.
- Kalshi changed its temperature source to The Weather Company during 2026. Actual settlements are used throughout.
