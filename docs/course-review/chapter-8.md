# Chapter 8 · Candle momentum (K线动能)

## 8.1 · Identify the move being measured

At 02:45–03:55 a decline reaches a low and an opposing large bullish candle follows. The instructor asks how convincingly the preceding decline was advancing. At 04:45–05:55 compare two possible continuations from the same location. The uses at 06:55–08:55 are selecting a stronger enclosing move, checking whether a trend may be ending and evaluating breakout quality. Momentum of a leg, control of a single candle and the MACD observations from Chapters 3–4 answer different questions.

## 8.2 · Trend bars

At 00:55–02:45 judge size, direction and effective retracements within the selected move. At 03:55–04:55 the highlighted windows illustrate why local divergence need not describe the whole leg. At 07:05–08:15 a wick records traded prices even if a body looks decisive. At 09:25–11:35 compare small bodies, opposing bars and interspersed ranges. An extended interruption carries more contrary information than one small candle. [Candle geometry](../../trading/definitions/candles.py) alone does not label a bar large relative to its neighbours.

**Effective retracement.** At 02:46–03:15 bars 1 and 3 break relevant highs against a decline. The instructor describes a local SMS. At 03:30–03:45 the second box has bullish candles but only one effective turn. In 8.7 at 03:07–03:18 he mirrors this for a rise, using a top fractal whose third candle breaks the preceding low. [Confirmed isolated points](../../trading/definitions/isolated_points.py) can supply candidate turns. Counting every opposing body or every promoted parent-level shift would answer different questions.

## 8.3 · Displacement and imbalance (位移、失衡)

At 02:05–05:15 displacement means a decisive move out of the previous trading area. A price change alone is insufficient. The diagrams at 06:55–07:35 and 09:35–09:55 use wick extremes.

| Geometric observation | Upward interval | Downward interval |
|---|---|---|
| Three-bar fair value gap (FVG) | High of bar 1 below low of bar 3 | High of bar 3 below low of bar 1 |
| Adjacent gap | High of bar 1 below low of bar 2 | High of bar 2 below low of bar 1 |

Equality leaves no interval. An FVG compares the outer bars. The middle bar can have traded through that interval. At 11:35–16:15 check the initial displacement, the trend bars, whether the result is rapidly filled and the phase of the move. A late burst may have a different meaning from the start of a move.

[find_unfilled_zones](../../trading/definitions/momentum.py) returns both kinds of candidate with original bounds and the zero-based position of the last formation bar. Supply **only consecutive closed bars through the evaluation time**. At 04:25–04:49 in 8.7 the instructor retains partial fills and excludes full fills inside the selected trend. Counting a later wick reaching the far edge as a full fill is our OHLC convention. An unfilled interval alone does not establish effective displacement.

## 8.4 · Distance for time spent

At 01:55–05:55 compare progress with effort. A slow rise, rapid bounce or flat response can be misread if only distance matters. At 07:07–07:25 time is the bar count on the same instrument, timeframe, session and chart source. Distance is the net vertical move. At 08:22–08:35 the two shaded spans each contain 52 bars. The fall covers much more distance than the bounce. At 09:55–11:15 reverse the comparison and measure the time for similar distance. At 12:35–13:55 the instructor warns against treating one large bar or high efficiency as guaranteed continuation.

## 8.5 · Overlap

At 01:45–02:55 compare progress in bodies and wicks, including overlapping groups of bars. The exercises at 04:05–08:35 grade the whole selected leg. At 05:40 an embedded range accounts for some overlap in a stronger leg. At 09:45–12:05 heavy overlap need not imply an immediate reversal and very little overlap is insufficient for entry. The exercise supplies visual categories, without a fixed percentage cutoff.

## 8.6 · Background first

At 02:25–03:25 compare the five-minute and one-minute views. At 05:15 the teacher says to check for a containing range before deciding whether the move warrants scoring. At 06:25–07:05 the roughly 250 visible bars are a chart-framing convention for the exercise. At 08:05–09:15 compare a leg escaping the range with a leg still inside the box. For the latter the teacher stops the assessment. Do not simply truncate every calculation to 250 bars.

## 8.7 · Scoring the move and recognising a change of control

The table at 03:15, narration at 03:35–06:25 and exercises at 08:45–24:55 qualify each other. [score_momentum](../../trading/definitions/momentum.py) applies the following arithmetic to annotations of one move.

| Component | Credit |
|---|---|
| Trend bars | +1 each for large trend bars exceeding half of all bars, aligned trend bars exceeding half, and at most three effective opposing retracements. Deduct 1 for **two or more** complex pullbacks. |
| Effective imbalance | +2 for one effective unfilled zone or +4 for two or more. Score the component once. |
| Overlap | +3 for almost none, +2 for light overlap, 0 for heavy or unclear. Time versus distance has no separate points. |
| Background | −2 if inside a range, otherwise 0. This is the table's rule when the exercise is still scored despite the screening advice in 8.6. |

**Denominator discrepancy.** At 01:50–02:16 the narration first says to compare large trend bars to the whole move. In an example of 100 bars containing 60 bullish trend bars it then discusses roughly 30 medium or large bullish bars. That implies a different denominator. The table and first exercise at 07:56–08:10 repeat the whole-move wording. The implementation follows that wording, with strictly more than half of all selected bars. For 100 total, 60 aligned and 31 large, direction earns one point and size earns zero. Counting only the 60 aligned bars would give size one more point. Revisit if the review class resolves it.

Unclear judgments get no credit or penalty. At 03:35–03:50 the narration includes exactly two complex interruptions despite ambiguous slide wording. At 04:51–05:21 the instructor discusses why gaps or FVGs may dominate in different markets and says to score once. If both are present, record both observations. The lesson gives no unique mixed-family selection rule. The caller supplies a single justified count. Do not sum both families or assume every geometric zone qualifies.

At 16:45–17:41 the BTC exercise gives 3 for trend, 4 for imbalance, 3 for overlap and no background deduction after price has left the range. The teacher accepts light overlap as plausible, which gives 9 instead of 10. The examples at 20:45–22:55 show why a weak rise can belong to a larger decline and why the range boundaries need checking. At 27:35–30:15 compare changing control within the structure and allow an unclear result.

The worksheet labels 1–4 weak, 5–7 intermediate and 8–10 strong. It gives no interpretation for zero or negative totals. The code preserves the raw components. The worked-score check reproduces arithmetic from supplied labels, without claiming automatic chart recognition or measured predictive accuracy.
