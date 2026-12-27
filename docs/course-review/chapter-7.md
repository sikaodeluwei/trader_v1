# Chapter 7 · Breakouts (突破)

## 7.1 · What crossed, and how convincingly?

At 03:45–05:25 the drawing marks structural extremes, channel lines, horizontal levels, range edges and pattern boundaries. A single candle may cross several. Specify the object before evaluating the break. Structural breaks inside a range may have little directional meaning.

At 06:55–07:20 the instructor distinguishes a pierce, a close beyond the boundary and follow-through. They are alternatives for the observed action, worth 1, 2 or 3 points respectively. The highest grade requires later evidence. A wick can still be a structural crossing under [Chapter 2](chapter-2.md). It earns less credit here. Neither fact proves the eventual outcome.

At 10:45–11:55 establish location and observe the next **one to three bars** for follow-through. At 12:45–13:55 compare the counter-directional pause with continuation and the circled overlap. The table at 14:15–14:35 and explanation at 14:58–16:45 distinguish required strength from supplementary action.

| Strength component | Points in the instructor's exercise |
|---|---|
| Position | Late trend −1, earlier trend 0. Horizontal levels and standalone ranges with no trend phase get 0. |
| Form | Broad channel 0, narrow channel 1, abrupt trend-bar break 2. |
| Follow-through | Highly overlapping non-trend bars 0, counter-directional non-trend pullback 1, same-direction non-overlapping trend bars 2. |

Keep the strength subtotal separate from the action points. The table marks strength 0–1 for observation, 2–3 as leaning toward validity and 4 as strong. A late broad break with heavy overlap actually sums to −1. The slide gives no category for that score. Preserve it without flooring it or inferring a trade. Missing future bars are unknown, distinct from observed weak follow-through.

At 16:25 the worked example combines a non-late move, a narrow channel and a counter-directional pause. [score_breakout](../../trading/definitions/breakouts.py) reproduces strength 0 + 1 + 1 = 2, with a separate 1 for the initial pierce.

## 7.2 · Three ways a break develops

- **Broad channel, 01:35–04:09.** Repeated probing and giving back ground can resemble a reversal. The demonstration includes a break of the lower line followed by a retest that holds. The alternative waits for a return to the channel origin. That origin can lie outside the initial breakout object.
- **Narrow channel, 04:45–06:55.** Shallow corrections and quick extension can combine an outside close with follow-through. At 06:24 the example allows immediate participation after both conditions in a non-late move. The instructor would pass on the late example. He defers the protective reference to later lessons.
- **Abrupt break, 07:15–08:55.** One or two large trend bars with small wicks and closes toward the extreme clear the boundary. A late burst may be exhaustion. At 08:16–08:35 the instructor explicitly waits for a break, pullback and renewed break. A suitable first high or low signal may never appear. The three illustrations can overlap. Leave the form unresolved if evidence is insufficient.

## 7.3 · Failed breaks (假突破)

At 01:55–02:15 a failed break cannot hold and follow through outside the chosen boundary. Price quickly returns inside and may push the opposite way. The examples separate three paths.

| Time | What was visible | Later evidence |
|---|---|---|
| 03:15 | Wick outside | Close back inside |
| 03:45–04:05 | Close outside | No follow-through in the illustrated next one or two bars and prompt return inside |
| 05:05–06:05 | Break and retest | Retest fails to hold and price returns inside |

Do not turn the second example's time span into a universal expiry. At 07:25–08:45 the instructor discusses disputed boundaries, late moves, larger opposing forces and liquidity. A chart cannot establish a participant's intent. At 10:05–12:55 he compares acting immediately with waiting for a pullback and asks for consistency. The stated trade-offs and homework at 14:15 require separate testing. They do not select a strategy for this project.

## Code comparison

Preserve the event times for crossing, closing, assessing follow-through and judging outcome. [BMS](../../trading/definitions/pullback_structure.py) and [SMS](../../trading/definitions/sms_structure.py) resolve structural events. They do not issue grades or get erased when price comes back. [Range observations](../../trading/definitions/trading_ranges.py) require caller-supplied outcomes. One break with several updates cannot be counted as several independent failed attempts. The scoring exercise operates on explicit annotations and makes no estimate of success probability.
