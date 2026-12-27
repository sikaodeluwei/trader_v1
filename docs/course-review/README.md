# Trading System V1 · Course review

**Current position.** All 42 numbered lessons through Chapter 9 Lesson 4 have a review record. The 1501–1509 follow-up classes are absent from this set. Lesson 9.4 at 22:00–22:35 points to 1509 for further examples.

| Review | Key question | What the software can do |
|---|---|---|
| [1 · Candle basics](chapter-1.md) | What price evidence survives aggregation? | Measure a candle, preserve an observed path, interpret a supplied shape, recognize strict and right-inside turns. |
| [2 · Market structure](chapter-2.md) | Which break occurred first, and on whose line? | Build three deterministic levels and evaluate caller-selected contexts. The approved rules in 2.5–2.7 depart from the instructor's examples. |
| [3 · Trading ranges](chapter-3.md) | What was known about this box when the decision was made? | Check supplied reactions and evaluate supplied MACD returns inside a time window. Lesson 3.4 adds decision examples and remaining questions. |
| [4 · Channels](chapter-4.md) | Which line broke and which trend might reverse? | Geometry and momentum reviewed. The spoken width conflict in 4.2 is recorded. |
| [5 · Other patterns](chapter-5.md) | Has the pattern completed or could the same drawing still change? | Examples and counterexamples recorded. No automatic shape recognition. |
| [6 · Pullbacks](chapter-6.md) | Is this one counter-leg on the selected level? | Check [double-doji evidence](../../trading/definitions/double_doji.py) on a supplied correction. |
| [7 · Breakouts](chapter-7.md) | What was visible at the crossing and what required later bars? | [Score the annotated action and strength separately](../../trading/definitions/breakouts.py). |
| [8 · Momentum](chapter-8.md) | Did the selected leg make sustained progress? | [Find unfilled price intervals and score supplied judgments](../../trading/definitions/momentum.py). |
| [9 · Reversals](chapter-9.md) | Which level or timeframe changed direction? | Compare the reversal examples with the existing SMS evaluator and the approved Chapter 2 exceptions. |

## Strategy examples

[Eleven supporting videos](strategy-aids.md) cover signal and entry candles, MACD, trend maturity, breakout evidence, a separate A-share approach, final defence, exits and position sizing. The notes identify the disputed daily risk number, the delayed-entry exception and the measurements now available in replay.

[Episodes 278 and 279](strategy-278-279.md) connect the foundation lessons to the instructor's trend and pullback method. The worked examples distinguish the larger direction, a developing correction and a possible entry. The application recording also includes a participant's alternative entry.

## First historical feature review

I marked three MNQ chart windows before looking at replay output, then checked the marks against exact candle values. Several visually convincing engulfing examples missed full body containment by a tick. One apparent high was an outside bar that needed background judgment. The software preserves the strict body test and leaves that outside-bar decision open. These visual marks are review examples without an instructor answer key.

One reproducible omission affected Chapter 7. Watching only the latest pivot on each side dropped 91 of 275 first crossings of confirmed levels in the three sessions. The replay now tracks each source to its own first strict crossing. Independent calculations found all 275 crossings after the change and another 329 across four additional sessions. A single candle can cross multiple levels.

| Check across seven sessions, 5m and 30m | Observations matched against separately calculated project rules |
|---|---:|
| Isolated points | 715 |
| Short / medium / long vertices | 395 / 56 / 6 |
| Body engulfs including same-bar extreme test | 337 |
| First crossings / subsequent closes | 604 / 1,791 |
| MACD crossovers / completed comparisons | 138 / 46 |

The comparison used a separate aggregation of the private minute export, including 1,932 five-minute and 322 half-hour bars. The two timeframes overlap. Across three intraday windows I also checked 252 successive five-minute closes and 42 newly completed half-hours for changing swing interpretations, pullbacks, structural crossings, open gaps, the selected medium defence and indicator timing. Repeated readings of the same move are dependent.

**Limits.** Completed MACD runs can miss the instructor's choice of swing. The sample includes very few long vertices and provides no profitability estimate.

## Second historical review · From observations to candidates

These are engineering interpretations for review. They preserve the hierarchy choices in [Chapter 2](chapter-2.md).

| Feature | Rule implemented | Judgment left open |
|---|---|---|
| Range | Combine consecutive same-kind isolated turns by their extreme. Look for shared horizontal wick levels on the last three or four alternating turns. Require the following close strictly inside. A separate six-turn test uses two initial anchors and four later penetrations that return inside, two per side. An outside close retires the fit until another turn is observed. | Near misses, whether reactions represent independent failed attempts and whether the range matters at this scale. |
| Channel | For two rising highs and lows, copy the slope through the lows to the opposite side. Mirror for a decline. Require contacts on both edges, subsequent responses and no outside closes. | Which fit is meaningful if a range also fits, and whether a channel is a flag. |
| Pullback | From a directional four-pivot group, measure elapsed bars and maximum retracement against the preceding leg before its first boundary crossing. Count retained opposing turns. Check older intact legs for an enclosing correction. | Quality, sideways complexity and which parent is relevant. A single turn can develop into several. |
| Reversal | Check the first SMS, a lower high and a lower low after a rise, mirrored for a decline. Allow either pivot order. Check for a return through the previous extreme by the creator break as a 2B candidate. | A genuine break, the speed of a failed extension, the creator selection and whether the larger trend reversed. |
| Signal and entry | Record opposing body engulfs and strict wick excursions that close back through the prior extreme. Test the immediate next bar and the engulfing bar itself when it crosses. Distinguish direction, close beyond, wick only, no break and delay. | Rejection geometry is intentionally broad. Strength, location, variants, same-area attempt count and any delayed exception still require judgment. |

The local journal keeps assessments separate from price evidence. Two-sided rejections produce separate questions. No historical assessment changes a rule or instructs execution.

**Checks.** Six additional MNQ sessions supplied 504 five-minute replay steps and 84 new half-hour closes. I checked contact geometry, broken boundaries, correction containment and reversal evidence at each step. A separate calculation on the same six session prefixes, including earlier bars for context, matched 1,007 directional signal observations and 1,209 entry tests, including 207 same-bar tests. These counts include overlapping observations, rejected cases and multiple readings of the same move. They measure implementation consistency. Independent course labels for discretionary judgments remain unavailable.

## How the lessons fit together

Consider a large rising candle near the upper edge of a possible range.

1. **1.1–1.2.** Identify the chart period. Measure the body, both wicks and the close. A positive close can still accompany seller advantage. Preserve observed tick order separately from an illustrative path.
2. **1.3 and 2.1–2.4.** Determine the relevant resistance and directional parent. Which extreme or creator was crossed? A wick may establish the crossing. A breach of both boundaries in a single candle needs actual ordering evidence. A confirmed SMS does not tell us how far a move will travel.
3. **2.5–2.8.** Name the structural level and the rule used to promote a point. A turn can exist on the short line and disappear on the intermediate one. Keep the decision-time picture separate from the final simplified drawing.
4. **3.1–3.3.** Separate a visit from a failed attempt. Check what box was justified at that time. Project its actual interval onto the indicator rather than moving an endpoint to capture a convenient return.
5. **3.4.** A burst through the top might be a temporary absence of opposition. A subsequent pullback and a failed escape have different meanings. The candle, the break and the range each answer only part of the question. No order follows from this example.
6. **4–6.** If the rise is correcting a larger decline, check whether reactions support a rising channel. A potential flag may develop into a more complex correction. A group of small candles in congestion fails the simple-pullback premise of 6.3.
7. **7–8.** Record the crossing and the close. Update follow-through only as later bars become available. Compare open gaps and overlap in the chosen leg. Do not use a later fill to remove a gap from an earlier assessment.
8. **9.** Test a reversal claim against the specified trend, defence and timeframe. A small reversal may be part of the larger pullback. Keep the instructor's inside-move interpretation separate from the project hierarchy.

## Authority and project direction

- Preserve every lesson's evidence, including ideas that cannot yet be automated. Link later corrections to earlier examples. Use the original narration and annotations to resolve transcription errors. Keep unresolved discrepancies visible.
- Reproduce the instructor's strategy first. Encode explicit decisions directly. Use AI for specific subjective judgments the strategy requires when calibrated measures are inadequate. A judgment must refer to the market context available then. Uncertainty about profit is never a reason to override a clear rule.
- Keep intentional project choices visible. In particular, a strategy using the project's three-point promotion rule cannot automatically be described as an exact reproduction of an instructor rule that depends on creator breaks.
- Evaluate alternative strategies separately. The goal is automated trading with positive net results after costs. Course fidelity, profitability in unseen historical data, live feed behaviour, paper execution and actual trading performance require separate evidence. No live connection, trading authorization or profitability result is implied here.

## Evidence and limits

The 42 primary recordings total about 13 h 53 min 09 s. All decoded to the end locally. The review used distributed samples and closer chart inspections, selected Mandarin audio passages in every lesson and supporting transcript excerpts where available. Timestamps are approximate navigation points. Decoding checks media access. It does not imply continuous viewing or a word-by-word transcript audit. Earlier specifications and published results were available during review, so this was not a blind experiment.

The two extra Chapter 2 Part 6 clips have durations that sum to the full lesson. Audio samples near the start, middle and end of each align with the corresponding half of the full recording. The full version was used. The Chapter 4 video review supersedes the text-only notes. No course media, raw transcripts, market exports or private evidence belong in this record.

**Verification limits.** The five homework inputs, the 16 labelled examples, synthetic turning points, structural counterexamples, ordered crossings and conditional range examples exercise different claims. They cannot establish accuracy on unseen charts. The earlier 812-group historical comparison applies to its frozen checkpoint and has not been rerun against these changes.

**For the next lesson.** Keep the 4.2 width contradiction, the denominator and mixed gaps in 8.7, and the two defences in 9.1 open for follow-up. Record chart reasoning, exceptions, timestamps and affected earlier conclusions. Reserve fresh examples for testing subjective decisions. The [worked checks](../../tests/test_course_assessments.py) reproduce lesson arithmetic from annotations and exercise price geometry using synthetic bars.
