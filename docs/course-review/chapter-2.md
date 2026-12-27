# Chapter 2 · Market structure (市场结构)

The key question for every chart is **which segment, on which chart, at which structural level, using what was known then?** A swing on one line can be a pullback on another. In the timestamps below, illustrated rules belong to the instructor. Numerical replays are original examples unless labelled otherwise.

## 2.1 · Trend and non-trend (趋势和非趋势)

- 01:55–04:45. In the chosen segment compare consecutive highs with highs and lows with lows. Rising highs together with rising lows support an uptrend. Reverse both for a downtrend. A counterexample in the middle matters even when the endpoints look directional.
- 06:05–08:45. Containment uses the full candle. A right-hand inside bar has not exceeded either boundary. A right-hand outside bar breaks both. A large body alone cannot establish either relationship.
- 10:05–14:15. Changing the marked portion changes the question. An up leg and down leg inside the larger selection need not establish an overall trend. Do not label every non-trend segment a confirmed trading range.

**Correction from 2.2.** Use the diagrams and relative movement. Two highs and two lows supply one comparison of each kind. Requiring two successive *increases* in each series would require three of each. The instructor withdraws the misleading extra wording.

**Code.** `market_structure.py` uses all consecutive same-kind comparisons. The offline segment wrapper reports insufficient evidence when fewer than two highs or two lows are available. The lower-level classifier alone falls back to non-trend in that case. Use the wrapper when the distinction matters. Exact price equality does not make a higher high or lower low.

## 2.2 · Pullback and BMS (回调结构)

- 02:05–03:35. The correction above supersedes the count wording in 2.1.
- 05:05–06:35. Identify the parent directional move first. A move against it can remain a pullback. BMS is a subsequent break of the preceding trend extreme, upward through the previous high in an uptrend, downward through the low in a downtrend.
- 11:15–14:15. The smaller counter-move inside a pullback has its own parent. A break on that smaller line cannot be substituted for a break of the larger parent boundary.
- 15:45. The wick counts because price actually traded there. The example does not require a close beyond the level.

**Code.** `evaluate_bms` checks the first qualifying crossing after an explicit pullback extreme. An earlier breach of the origin invalidates this context. Strict crossing excludes a touch. The caller is still responsible for selecting the parent and the pullback. See the ordered-path experiment below.

## 2.3 · SMS (反转结构)

- 02:15–03:55. In an uptrend, identify the low that produced the extreme high. A break below that creator low establishes SMS. In a downtrend the creator is the high that produced the low. Distinguish the point that is broken from the extreme it produced.
- 05:25–08:45. The diagrams separate a structural change from what price eventually does. A new parent extreme first means continuation for this context. Redefine the context before looking for another SMS.
- 09:50–13:35. A sideways selection lacks the directional parent required for a reversal question. At 16:55 the same counter-move is discussed relative to different preceding legs. A structural break cannot guarantee an extended reversal.

**Code.** `evaluate_sms` handles these cases given explicit creator and extreme points. The offline wrapper uses same-level canonical vertices. It verifies chronology and role, but cannot prove a human selected the right creator. The instructor uses proximity as an aid. A universal nearest-point selector is not established.

### Why ordered data matters across 1.1, 2.2 and 2.3

In the synthetic uptrend exercise, the upper boundary is 120 and the lower one 95. The selected BMS origin and SMS creator coincide for this example. Both paths produce exactly O 107.5, H 121, L 94, C 107.5.

| Observations between open and close | First strict break | BMS | SMS |
|---|---|---|---|
| 95 → 120.5 → 94 → 121 | Upper at 120.5 | Confirmed | Parent continued |
| 120 → 94.5 → 121 → 94 | Lower at 94.5 | Invalidated pullback | Confirmed |
| OHLC only | Unknown | Ambiguous | Ambiguous |

The first path reaches the final low before the final high. Choosing the first global extreme would get the event order wrong. The second path reverses the trap. Both failed before the offline adapter passed the path through. The fix uses the first strict crossing among the supplied prices. Treat the input as authoritative only if the source actually captured that order. OHLC agreement cannot establish completeness. This change concerns observations after the selected pivot. It does not infer ordering inside the pivot bar or change structural promotion.

## 2.4 · Period and level (周期和级别)

- 03:25–07:45. Grouping the tape makes it readable. Time bars and trade-count bars illustrate different groupings. Period describes the observation chart.
- 09:15–12:05. Scale is relative to the chosen reference movement. At about 10:45 the instructor cautions against forcing a uniquely exact chart period.
- 13:25–16:25. The choice affects holding horizon, context and exposure. The top-down review and example spacing between charts are study habits. The slides do not supply mandatory position sizes for a strategy.

**Code.** A period label and a selected SHORT, MEDIUM or LONG line are independent. The offline engine does not automatically choose a chart or synchronize several charts. Preserve the chart period when recording every judgment.

## 2.5 · Short-term line (短期结构)

- 05:15–08:25. The apparently failed SMS motivates the same-level rule. Connecting a child point to a parent point can manufacture a break. Revisit the original drawing after 2.8.
- 10:35–13:35. Mark isolated points from left to right and connect like levels. In a same-kind run retain the effective extreme. Preserve the observations behind a simplified line.
- 14:45–15:05. A later high/low pair inside an earlier pair may be collapsed. If one end escapes the earlier pair, retain the turn. At 16:25 the instructor acknowledges disputes about minor turns. Check the internal break evidence.

**Approved project choice.** `short_term_structure.py` uses fixed, left-anchored non-overlapping pairs with inclusive containment after same-kind cleanup, retaining the earlier equal extreme. The instructor's examples do not uniquely determine the pairing origin. The [pair-alignment decision](../superpowers/specs/2026-09-10-short-term-pair-alignment-clarification-design.md) explains why sliding the start by one is a different algorithm. Later advice about unfinished charts in 2.8 matters even though the completed offline line stays unchanged.

**Replay.** Alternating L90, H110, L95, H109 leaves L90, H110 on the line and retains the suppressed points separately. Changing H109 to H111 keeps all four. Shifting the start of the history can change pair membership. A moving window is not automatically equivalent to an incremental line.

## 2.6 · Intermediate structure (中期结构)

**The disputed rule.** At 02:45 the instructor starts with a previously defined uptrend. Breaking the short low that created a short high confirms that intermediate high. Breaking the relevant intermediate high upward confirms the intervening intermediate low. Mirror this for a downtrend. At 04:45 the potential/confirmed distinction is explicit. At 06:35–08:45 the drawing changes as each break arrives. At 10:55 the example runs in the other direction.

**Where confusion arises.** Around 13:55–14:45 the intermediate zigzag is simplified into a longer leg. Visible intermediate-looking turns in the detailed sketch are not all retained. The chosen parent, which short low created a high, and whether an inside turn has already been erased affect the answer. At 20:55 the teacher works through a marked chart. Part 7 revises segments of these earlier drawings. A dot drawn over another point can hide a small price difference.

**Approved project choice.** [Medium design](../superpowers/specs/2026-09-02-medium-term-structure-design.md). `medium_term_structure.py` uses cleaned short vertices. A high must be strictly above the previous and next short highs, a low strictly below its two low neighbours. Preserve the later confirming vertex and separate provisional candidates. Creator/break observations can be retained as evidence. They have no vote in canonical promotion.

**Concrete divergence.** I replayed alternating L90, H110, L95, H120, L94. Under the illustrated uptrend reading, if L95 created H120, reaching 94 has already crossed the creator. The project still reports H120 as potential. Add H116 and the project now has 110 < 120 > 116. The pivot is at index 3 and the confirming short high at index 5. Its own confirmation may arrive later still. In another replay, replacing the final pair with L97, H118 suppresses that pair as inside. The visually lower H118 is then unavailable as a confirmation neighbour. These differences are expected.

## 2.7 · Long-term structure (长期结构)

- 01:35–03:55. The opening reviews four issues. The short-line inside merge is disputed and deferred. Two intermediate bends are corrected where the proposed break fell short or the move was inside. The homework's 100-candle restriction is relaxed to keep the drawing meaningful and readable.
- 05:25–08:45. The instructor applies the creator/break idea one level higher. Around 11:13 a confirmed high still leaves the next low undecided. Do not promote both at the same instant.
- 12:05–16:55. Connect the confirmed points of the same level. Inspect the intermediate line beneath the longer one. A larger chart is a practical viewing aid.

**Approved project choice.** [Long design](../superpowers/specs/2026-09-03-long-term-structure-design.md). `long_term_structure.py` repeats strict three-point promotion over cleaned medium vertices. It does not rescan raw candles or promote suppressed vertices. Preserve that distinction when later strategies refer to an instructor-defined long point.

## 2.8 · Common mistakes (级别划分的常见错误)

- 02:55–10:35. Revisit 2.2 and 2.5 drawings. Redraw the line at one level before judging a break. SMS marks a possible transition and says nothing definite about its eventual distance.
- 11:35–17:05. Changing how many bars represent the same move can change visible intermediate points. The instructor uses a 250-bar viewing guideline and switches charts. The project's 250-bar offline window does not choose the correct chart automatically.
- 19:05–20:45. A hypothetical break above point 5 would confirm the candidate at 6 in the illustrated scenario. In the second sketch the immediate creator at 3 can disappear if merged into 2. A break of 3 alone then looks very different in the two drawings.
- 23:45–24:45. The instructor clarifies the apparent double standard. Keep the internal structure visible while the outer extreme remains unresolved. Simplification after the outcome can be appropriate. A potential setup can disappear. Replaying a final drawing as though it existed earlier would erase the decision the trader actually faced.

**Code and follow-up.** The project retains suppressed observations separately. Its completed offline hierarchy is deterministic. A future live replay must reconstruct each decision from data available by that instant and keep revisions distinguishable. `confirmed_by_index` is a source position, not a timestamp of tradable knowledge. The descriptive trend-start anchor in `segments.py` does not enter the promoted line.

## Chapter conclusion

Keep the three approved structural choices. Part 8 explains part of the teaching discrepancy through timing, but it does not make creator breaks equivalent to strict same-kind comparisons. When the strategy is introduced, mark every rule that depends on one of these disputed points. Compare the two interpretations on recorded examples before attributing differences to execution or AI judgment.
