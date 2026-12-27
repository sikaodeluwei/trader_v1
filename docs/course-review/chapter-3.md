# Chapter 3 · Trading ranges (交易区间)

## 3.1 · Formation

**What counts.** At 02:15–03:55 the examples distinguish an ordinary horizontal range, a tilted one and a narrow one. Treat apparent width in context. The percentage and doji illustrations do not fix universal thresholds. The trainer's quoted frequencies are claims to validate independently.

**Replay.** At 05:05–07:35 he draws the first extreme, the opposite turn, then the retest. Three relevant reactions spanning both sides support a potential box. His ordinary-range confirmation requires two unsuccessful upward attempts and two unsuccessful downward attempts. The order can start on either side. A fifth visit does not predict the direction of departure. The instructor's chart permits judgment about a rejection just shy of the line.

**Why it matters.** At 07:55–10:25 the instructor frames the move as temporary disagreement. Around 12:05–17:05 the same visual pause can precede continuation or a different trend. The accumulation/distribution story is a proposed explanation. The future path is unavailable at the time of the box.

**Code check.** I replayed an ordinary interval with resistance 110, support 100 and three externally judged failures (upper, lower, upper) through `evaluate_range_formation`.

| Fourth observation on lower side | Result |
|---|---|
| None, touch only or unresolved | Potential |
| Qualified unsuccessful attempt | Confirmed |
| Successful break out of the range | Unresolved lifecycle |

The evaluator counts supplied events. It cannot infer a failed attempt from a wick, determine whether a box remains active or generate a signal. The [original annotation contract](../lessons/chapter3-lesson1.md) remains applicable.

## 3.2 · Drawing and reading the box

- 02:15–04:25. The first replay accepts a near miss as a defence. The counterexample has several upper reactions but a weak provisional lower response that the instructor later rejects. Counting lines or touches alone fails. Record what was knowable before that revision.
- 05:15–08:05. Seek meaningful contact with multiple candles, revising the lines as evidence develops. A body, wick or a slightly tilted drawing may fit. In one diagram two contacts matter more than a single deeper excursion. There is no fixed distance formula. Preserve the earlier version of the box when evaluating an earlier decision.
- 08:55–10:55. A forceful move may reflect little immediate opposition (真空效应) and fade when the other side responds. Several consecutive large same-direction bars are less characteristic. This answers the Chapter 1 homework question about whether a strong-looking candle guarantees continuation.
- 12:05–14:45. Compare volume with net progress. Look for repeated wicks and apparent breaks that reverse. These are three separate clues. None identifies participants or order flow by itself.
- 14:45–17:05. Flat, intertwined moving averages and price moving back and forth around them can draw attention to a candidate. A different timeframe can make them look directional. Spot the clue first and investigate the range independently. Starting from a known box and finding supporting indicators afterwards is a weak test.

**Code check.** These six tendencies do not add six mandatory tests to 3.1. Keep the [detailed notes](../lessons/chapter3-lesson2.md) for drawing choices, examples and revisions. In particular, the course's loose instruction to find examples of overlap for practice cannot replace the explicit formation criteria.

## 3.3 · Scale relative to a chart

- 02:15–05:45. Define the box before looking at the indicator. Exclude the approach and departure. Align its left and right edges with the indicated MACD line, distinct from the signal line and histogram. The precise time interval matters even if the price boundaries admit judgment.
- 06:35–09:05. A qualified return falling clearly short of zero suggests smaller scale. A return to the zero region suggests the current scale. A clear overshoot suggests a larger one. Reverse the sign for an approach from below. A later touch outside the box cannot rescue an earlier shortfall.
- 10:45–11:12. The instructor points to several returns and selects number 2 as deepest. 11:55–13:11 shows repeated crossings and the tolerance for a slight miss. The recording supplies no calibrated near-zero tolerance.
- 15:15–15:35. The apparent 40-minute touch comes too late. The same interval fits a 35-minute example. The later 350-minute chart concerns a different box. Neither is a mandatory step size. At 17:25 the handwritten comparison inside A–B ranks boxes 1, 3, 2 from largest to smallest.

**Code check.** The [range-scale module](../../trading/definitions/trading_range_levels.py) from the local Lesson 3 work takes a selected window, qualified returns and supplied indicator values. It does not compute MACD or search charts. I supplied three successively deeper returns from above (0.4, 0.01, −0.3), explicitly labelled short, near and beyond zero. Ending the window at the first, second or third return produced smaller, current and larger respectively, despite using the same later evaluation cutoff. The numbers are synthetic. They define no threshold. The full rules and engineering tie policy are in the [scale notes](../lessons/chapter3-lesson3.md).

## 3.4 · Why apparent range trades fail (如何在交易区间内交易)

**Purpose.** At 00:35 the instructor introduces common errors. At 13:25–14:25 he returns to the main purpose of this chapter. Read a range as a whole within the larger movement, watch how it resolves and allow for continued sideways development. The trading examples illustrate reasoning before the complete method has been taught.

| Video example | Observation and reasoning | What a future strategy would have to establish |
|---|---|---|
| 01:55–03:05 | With subsequent candles hidden, a small nested range looks ready to break. A move beyond an edge can return immediately. Chasing at the top or bottom and treating each break as a trend start are related mistakes. | Which range was visible, what level was crossed, and whether follow-through or a retest was actually seen. |
| 03:05–05:45 | An attractive signal near the middle can leave little room relative to a defensible stop. Moving the stop arbitrarily close disguises the problem. | Plausible protection and target levels at the decision time. The instructor allows passing on the trade. |
| 06:41–08:15 | The instructor describes short-duration trades toward the interior from opposite edges. The examples contrast the farther relevant protective extreme with a nearer objective. | How edge proximity, invalidation and a usable target are defined. No exact middle band or fixed stop distance is taught. |
| 08:25–09:45 | A strong bar can reflect a temporary vacuum. The alternative example waits for actual evidence after a break. A retest reaches the edge, while a pullback might stop short. | Separate a within-range idea from a trend-continuation idea. The illustrated reward multiples belong to an example. |
| 10:15–10:55 | A later enlarged box makes an earlier entry look central. On the original lower line it was at the edge. Even a second opportunity can lose. | Determine which boundary revision was available then. Keep outcome separate from rule compliance. A later loss cannot change the earlier location. |
| 11:55–12:45 | The instructor illustrates a channel, weakening progress and two failed attempts around an isolated level. He discusses reducing exposure but points elsewhere for detailed management. | Refer back to 1.3. Wait for the channel, entry and management lessons before coding position changes. |
| 13:25–14:45 | A long stretch of oscillation can be treated as one corrective movement at a larger scale. A continued range can grow. | Recognize unresolved development without forcing an exit direction. Review session 1503 is mentioned. |

**Lesson outcome.** Keep the failed examples, exceptions and open definitions. There is no complete order specification here. The project has no calibrated edge zone, entry classifier, position sizing, stop or exit policy. These examples do not authorize orders or demonstrate profitability.

## Chapter conclusion

Formation, location, relative scale and a trading decision are separate judgments. A concrete check for future replay is to hide all candles after the example at 10:15 in 3.4. Ask where the original lower boundary was, then reveal the expansion and the losing outcome separately. A system that edits the original decision using the later box has introduced look-ahead bias.
