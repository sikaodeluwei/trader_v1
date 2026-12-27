# Chapter 1 · Candle basics (K线基础)

## 1.1 · Reading a candle

**What the instructor wants us to see.** The rice-market story introduces recording price. By 06:05 the instructor distinguishes a chart representation from the forces moving prices. The proposed edge depends on both win frequency and payoff relative to losses (06:45–07:25). This is the motivation for studying recurring patterns. Neither the historical story nor a familiar pattern establishes an edge. The opening refers back to the older 0201 lesson, which was not among the available recordings.

- 07:35–08:35. Name open, high, low, close **and period**. The instructor circles the fifth element. Identical numbers on different periods are different observations. Chart colours vary by convention (12:05).
- 09:05–10:35. Draw the path behind the candle (折线). A simple path illustrates how price got from open to close, visited both extremes and left wicks. Around 10:05 the instructor draws extra oscillations beside the red example and accepts another path. Given a period and a complete path we can form a candle. The inverse has many answers. Without ordered data, a diagram cannot prove which boundary broke first.
- 13:05–13:35. Body size and location introduce momentum (动能). Compare effort with the movement retained at the close in 1.2.

**Exercise replay, 14:15.** I read the five problems from the slide. For each, I supplied two illustrative paths, O-H-L-C and O-L-H-C, to `analyze_prices`. Neither was claimed as the original tape. All ten returned the expected OHLC and side. Four exercises retained different extreme paths. The constant price was identical in both orders.

| One-day OHLC | Body | Reading from available information |
|---|---|---|
| 100 / 110 / 95 / 105 | Up | Half the rise from open to high was retained. |
| 150 / 152 / 140 / 145 | Down | Close is above the low. The sequence of the bounce is unknown. |
| 200 / 220 / 198 / 200 | Flat | A large excursion above open left no net gain. |
| 50 / 50 / 50 / 50 | Flat | No excursion. Same body direction as the preceding example, very different evidence. |
| 300 / 350 / 250 / 250 | Down | Price closed at the low despite having traded above open. |

**Code.** `trading/definitions/analysis.py` preserves path information. `trading/data/candles.py` carries start/end and interval grouping. A bare `Candle` contains only OHLC, so its caller must retain timeframe. Test a future strategy with different intrabar orders before using it where event order matters.

## 1.2 · Trend and non-trend candles (趋势K线 / 非趋势K线)

03:05 introduces the link to structure and later entry signals. Ask which side demonstrably prevailed on this candle. If neither answer is convincing, the candle is non-trend. A directional body alone cannot answer the question.

- 05:55–07:35. In rising-body example 4 the upward push gives most of its ground back. The instructor compares this to an attacker driven back from a gate. Sellers prevailed despite a positive close. Example 5 reverses the rejection.
- 08:45 and 11:35–12:45. Compare two-sided struggle, little retained movement and a failed sell-off bought back by buyers. In falling-body example 5 the buyers prevail. A large total range can still show unresolved competition.
- 14:15 summary and 15:35 exercise. Identify the advantage on actual examples rather than relying on candle colour. The task requires judgment when assigning a shape.

**Code check.** Read the summary against the ordered examples and queried all 16 entries in `trading/definitions/candles.py`. B means buyer, S seller, – unclear.

| Family | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| Bull | B | B | B | S | B | – | – | – |
| Bear | S | S | S | S | B | – | – | – |

The known-label mapping matches. The slide groups examples by outcome, so the numbered walkthrough matters. `classify_candle` is still unimplemented. Close position and body ratios are evidence, not instructor-specified cutoffs. Reserve fresh charts for testing ambiguous examples, including the distinction between indecision and a one-sided rejection.

**Reading the assignment at 15:37.** The actual 13-bar exercise is harder than the silhouettes. For example, number 6 has a large rising body with almost no giveback. Number 7 also closes up but leaves a conspicuous upper wick and retains little of its excursion. My provisional readings are buyer advantage for 6 and seller advantage for 7. The two-sided wicks and small body at 8 make it hard to choose a winner. These are practice judgments, not an instructor answer key. Do not train and then score a classifier against these same interpretations. Chapter 3.2 gives a counterexample to equating strength on one candle with continuation.

## 1.3 · Isolated highs and lows (孤立高低点)

- Around 04:05 the strict low has **both** a lower high and lower low than each neighbour. Reverse both comparisons for a high. Use full extremes regardless of body colour. A candidate precedes right-side evidence.
- 05:55. Right-side containment can still qualify. At 06:55 the middle candle extends on both sides. Its role depends on the preceding rise or fall. An inside right candle alone cannot settle this outside-middle example.
- 07:55–08:55. Variations include tentative turns, an unusually long wick and a later bar taking over an earlier extreme. Update what is known as bars arrive. Keep the time of recognition distinct from the time of the extreme.
- 10:25. Treat an emerging turn as a possible pullback. Later continuation or reversal resolves the larger pattern. Hindsight makes the change of direction look obvious too early.
- 13:05–15:25. Key levels 2.0 (关键位) are lines at isolated highs and lows. Observe the next encounter, including a failed break, a near miss and repeated defences of support. Repeated holds are qualitative evidence. The lesson sets no numeric confidence multiplier.

**Code check.** I replayed synthetic high/low pairs through `DeformationAwareIsolatedPointTracker`. (6,4), (9,7), (8,6) confirms a strict high. Changing the third to (8,7.5) confirms by containment. (6,4), (9,2), (8,3) yields no recognition. This last case needs the background judgment demonstrated at 06:55. `key_levels.py` creates lines from confirmed points and supports more-extreme replacement. It does not track the sequence of tests or decide when to start a fresh level. More-extreme replacement within a swing should not be used as a permanent rule for all subsequent swings.

## Chapter conclusion

The path, candle and turning point answer different questions. Carry forward the timeframe, known price order, observed advantage, confirmation time and relevant previous level. A local high alone cannot tell us whether a reversal has happened. The main missing capabilities are raw-shape interpretation, context-dependent turns and tracking what happens at each level. The instructor refers to a follow-up review lesson 1501. Its corrections, if any, remain unverified.
