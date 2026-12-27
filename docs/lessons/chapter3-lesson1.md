# Chapter 3, Lesson 1 — 认识交易区间（1-3-1）

## Scope and source

This lesson adds a small course-knowledge component to Trading System V1.
It does not define a strategy. Development starts at the preserved Chapter 2
checkpoint `164f438ec9339fff483dd9f0f9ceb486982cc963`, on the separate
`codex/chapter3-lesson1` worktree branch.

**Source reconciliation completed on 2026-10-17 for the supplied transcript
and all 17 screenshot slides. The original MP4 frames and audio were not
independently reviewed.** Earlier summary-only and user-reported slide
references are superseded by direct inspection of the following originals in
the user-specified Chapter 3 course folder, outside this repository:

| Actual source | Verification |
| --- | --- |
| `slides/Chapter 3_part1_认识交易区间.pptx` | 24,858,276 bytes; SHA-256 `88ed64c61e6f3a6bc5847f31d5d54e55c5cfdb124aa6438e40fa3e453451c906`; 17 slides in presentation order. All 17 embedded PNG screenshots were visually inspected, including charts and handwritten marks; slide 1 also has a native chapter/part title. |
| `第3章（交易区间）第1讲：认识交易区间（1-3-1） (1).txt` | 20,385 bytes; SHA-256 `6c6b7382ddb6c50a00c83f7eb599d7cc77e5388dfb2ca9422ac1dfd14c3d635b`; complete Chinese text read from opening through closing/homework. It identifies itself as a TurboScribe transcription and supplies one coarse `(0:01 - 19:51)` interval. |

Slide numbers below refer to positions in this actual 17-slide PPTX collection,
not inferred video frame numbers. Screenshots were read directly from their
embedded image bytes; no chart geometry was reconstructed from slide text.
The transcription has recognition errors and some inconsistent wording; it
is not an independently verified record of the MP4 audio. No precise per-slide
audio timestamps or missing video frames are claimed.

This pass changes documentation only. No demonstrated contradiction requires
a production-code or test change. Reconciliation of the supplied evidence is
complete; subjective definitions remain unresolved as stated below.

Chapter 2's published `COHORT_PASS` and 812/812 comparisons are preserved
historical results, read from checkpoint metadata, not new validation claims.
No historical cohort validation is repeated here.

## Verified slide and transcript inventory

| Slide | Visually verified content | Consequence for this component |
| --- | --- | --- |
| 1 | Textbook definition: price oscillates inside a range, with resistance above and support below. | Keep both explicit boundary roles; no OHLC-only automatic selection. |
| 2 | Ordinary-range schematic, including an excursion above resistance, horizontal/no clear inclination description, and the instructor's 80% failure/continuation claim. | Allow externally judged failed penetrations; the percentage is not an approved statistical input. |
| 3 | Two blue-box candle-chart range examples, including later movement outside the boxes. | Examples, not a deterministic box-fitting or forecasting algorithm. |
| 4 | Sloping-range schematic with handwritten emphasis on inclination and slightly stronger side; excessive inclination may be treated as a trend channel. | Retain an external type label; no accepted slope/time threshold. |
| 5 | Sloping candle-chart example inside a tilted blue area. | No automatic channel/range classification or fitted boundary. |
| 6 | Narrow-range schematic, market-dependent 1%–3% wording, high breakout-failure claim and “超过连续3根十字星” wording. | No universal width cutoff or exact doji-count classifier. |
| 7 | Narrow-range candle charts with blue boxes and a hand-circled/arrowed doji cluster. | Confirms the visual illustration; contextual doji and the exact count remain undefined. |
| 8 | Hand-drawn rising-entry example: upper reaction, lower reaction, return to upper, then a circled revisit to the lower boundary. Upper annotations count attempts; other 1/2 labels identify boundaries. Several upper return paths are sketched. | With the transcript, distinguishes three-point potential evidence from the fourth unsuccessful validation; a circled arrival alone is not failure proof. |
| 9 | Hand-drawn falling-entry example with global sequence 1 lower, 2 upper, 3 lower, 4 upper and a circled 5 lower. Point 4 slightly penetrates resistance before returning. | Points 1–3 are potential; 1–4 establish two unsuccessful validations per side. Point 5 has no guaranteed breakout/failure outcome. |
| 10 | Coach's explicit definition: two unsuccessful upward attempts AND two unsuccessful downward attempts. The schematic labels each side 1/2; the second lower reaction is drawn above the support line. | Supports conditional ordinary-range confirmation and externally judged near-misses; exact contact/crossing is not required. |
| 11 | Disagreement explanation, illustrated with higher-high/higher-low and lower-high/lower-low trend diagrams. | Market explanation and existing Chapter 2 context, not a new hierarchy rule. |
| 12 | Turnover/disagreement explanation; round numbers, support/resistance and news are listed as possible locations/causes. | No participant or news inference from this annotation input. |
| 13 | Three proposed turnover pairings: smart money/retail, retail/retail, smart money/smart money, with continuation/termination descriptions. | Explanatory theory; participant identity and future direction are not observable here. |
| 14 | International/domestic institutional-loss anecdotes presented as supporting examples. | Record only their role in the explanation; the anecdotes and numbers were not independently fact-checked or made model inputs. |
| 15 | “加油站” for a trend that has not ended; “产房” for a trend about to end. | Retrospective/contextual explanation, not a prediction or trade signal. |
| 16 | “是底不反弹，反弹不是底”, two candle-chart examples, and stocking/markup-or-markdown/distribution metaphors. | No bottom detection, institutional-position inference or execution logic. |
| 17 | “拥抱交易区间” message with Great Wall beacon-tower and highway-service-area illustrations. | Learning perspective, not executable behavior. |

The complete transcript additionally explicitly identifies ranges with
nontrend in ordinary course language; explains drawing horizontal boundaries
through as many relevant body/wick contacts as practical; distinguishes three
known turning points from the still-awaited fourth; permits a near-miss or
small false penetration in a validation; and cautions that participant turnover
cannot be identified from the chart in advance. Its opening question about
all ranges being pullbacks is described as beyond this lesson, and its closing
assignment requests lesson notes. These passages add no deterministic detector,
trade-entry rule, or approved empirical probability.

## Source-to-implementation reconciliation

| Current contract | Actual evidence | Reconciliation result |
| --- | --- | --- |
| `POTENTIAL`: at least three externally relevant reactions covering both sides | Slides 8–9 and the transcript's explanation that points 1–3 can be treated as potential before point 4 appears. | Matches the illustrated minimum. The diagrams alternate; accepting other externally qualified mixed-side ordering is a minimum-rule API allowance, not an additional illustrated course pattern. Whether/how such events are independent remains discretionary. |
| Ordinary `CONFIRMED`: at least two explicit unsuccessful attempts at each side | Slide 10's written definition, slide 9's points 1–4 and the transcript's repeated two-up/two-down explanation. | Matches conditionally on external event meaning; no entry, continuation or fifth-point outcome follows. |
| Distinct `TOUCH`, `REACTION`, `UNSUCCESSFUL_ATTEMPT` | Slide 10's lower second reaction above support; slides 2/8/9 show failed penetrations; transcript explicitly discusses not quite reaching a level and a small false break. | No demonstrated need for code changes. A bare touch is still not proof of failure; externally annotated near-misses and failed penetrations already fit. |
| Caller-selected body/wick anchors | Transcript's drawing instruction; charts in slides 3/5/7/16. | Keep annotations external. “As many as practical” does not define a fitting algorithm or require isolated-point provenance. |
| `known_at_index`, observation availability indexes, undated default | Transcript describes a provisional line followed by later validation and waiting for the fourth event; slides 8–10 are static examples. | Compatible engineering consistency safeguards, not course-taught index formulas. Neither a contact bar nor a hindsight-drawn boundary proves earlier knowledge; exact failure resolution time is not supplied by the lesson. |
| `SUCCESSFUL_ATTEMPT` makes the supplied context `UNRESOLVED` | Slide 9/transcript warn that point 5 is not guaranteed to break; no complete successful-breakout lifecycle is taught. | Conservative engineering guard, not a taught range-invalidation transition. It must not be interpreted as denying that earlier four-point formation occurred; existing evidence counts remain available. |
| Chapter 2 `NON_TREND` does not automatically populate Chapter 3 | The transcript explicitly treats nontrend/range as the same broad course concept; slide 1 also requires a support/resistance area. | Preserve the conceptual statement in the summary, while retaining the engineering requirement for explicit boundary/event evidence. No Chapter 2 state algorithm is changed. |

No literal price-equality test, obligatory raw-wick crossing, stronger ordering
requirement, probability, lookback, or boundary-fitting rule is justified by
these sources. The component remains an evaluator of externally qualified
annotations, not an independently validated automatic course-pattern detector.

## Knowledge extraction

| Category | Lesson content | Implementation consequence |
| --- | --- | --- |
| Explicit definition | A trading range oscillates between support and resistance without a clear trend. | Record explicit boundaries and labels; OHLC alone does not establish a range. |
| Explicit types | Ordinary/horizontal, sloping and narrow ranges. | Preserve the caller's type label. Do not infer slope or narrowness. |
| Conditional objective rule, slides 8–9 with transcript | Three relevant boundary reactions with evidence at both resistance and support suggest a potential range. | Count externally attested distinct reactions; three single-boundary reactions are insufficient. |
| Conditional objective rule, slide 10 and transcript | Two unsuccessful upward attempts and two unsuccessful downward attempts confirm an ordinary range. | Count explicit unsuccessful-attempt labels separately at resistance and support. |
| Discretionary drawing | Connect as many relevant candle contacts as practical; body or wick contacts may be used. | Accept caller-selected anchors. Do not optimize contacts or require isolated points. |
| Discretionary judgment | Which contacts are relevant, what counts as near, a reaction, a distinct attempt, failure or false breakout. | These meanings remain external annotations, not inferred facts. |
| Description awaiting definitions, slides 6–7 and transcript | The slides say “超过连续3根十字星”; the transcript also refers to “连续三根”. | Do not silently choose >3 or >=3, equate contextual doji with Chapter 1 exact open=close, or build a narrow-range detector. |
| Market theory | Disagreement and turnover between participants explain ranges. | No institutional/retail activity inference from OHLC. |
| Retrospective explanation | A range can precede continuation or reversal. | No forward prediction or continuation/reversal classification. |
| Empirical claims | Instructor's 80% failure and 50/50 direction statements; market-dependent narrowness percentages. | No probability, threshold or quantitative model input is approved. |
| Deferred definitions | Boundary selection, slope, narrowness, breakout success/failure, invalidation and later range lifecycle. | Await later course material and explicit calibration decisions. |

“Potential” does not mean confirmed. Insufficient evidence does not mean a
range is absent. Chapter 2 `NON_TREND` is a separate structural classification,
and neither a range label nor a single doji proves Chapter 3 formation.

## Reused architecture

The existing course-first pattern separates observations, labels, measurements
and interpretation. Chapter 3 follows it in
`trading/definitions/trading_ranges.py`:

- Reuse `MarketSegment` and its inclusive index bounds from Chapter 2.
- Reuse `KeyLevelKind.SUPPORT` and `RESISTANCE` for boundary roles.
- Keep existing `KeyLevel` unchanged: its documented provenance is a confirmed
  isolated point. Lesson 1 body/wick anchors need not have that provenance, so
  a `RangeBoundary` holds explicit `BoundaryAnchor` values instead.
- Leave `Candle`, geometry, `get_side`, raw candle classification and the
  canonical isolated → short → medium → long hierarchy unchanged. These remain
  useful upstream context; none supplies automatic range confirmation.
- Leave the offline analyzer, market-state outputs, BMS/SMS, validation payloads
  and all frozen scientific artifacts unchanged. The new function is an
  independently importable domain companion, not a new analyzer output field.

## Explicit input contract

`TradingRangeContext` supplies a segment, a `TradingRangeType`, an upper
resistance boundary, a lower support boundary and chronological observations.
Every boundary contains at least one finite price anchor. Anchors are caller
choices, not measurements generated by this component.

`BoundaryAnchor.index` locates the candle contact. It is **not** the time at
which the analyst selected that boundary. The optional
`TradingRangeContext.known_at_index` records when the entire supplied annotation
was actually known, including boundary selection and every supplied outcome.
It must be an integer at least as late as every anchor and observation index.
It may be later than the analyzed segment's end for retrospective annotation.

For example, anchors at candle 0 and reaction evidence known by candle 4 do
not prove that boundaries selected at candle 9 were available at candle 4.
The complete annotation must instead carry `known_at_index=9` (or a later true
knowledge time). An anchor at 9 cannot be included in an annotation claimed
known at 3. An unsuccessful attempt known at 4 likewise cannot belong to an
annotation claimed known at 3.

When omitted, `known_at_index=None` explicitly leaves historical availability
unknown; neither the first anchor, third reaction nor last attempt is silently
substituted as a boundary-selection time. The result retains this metadata in
`result.context.known_at_index`. It provides no `formed_at` timestamp. These
are caller-supplied offline annotations with lower-bound consistency checks,
not independent proof of the caller's actual knowledge time. No streaming
state, historical prefix query or automatic as-of filtering is introduced.

Ordinary boundaries must be horizontal and upper must exceed lower. Sloping
and narrow labels may retain multiple anchors; the module does not fit,
interpolate, extrapolate or certify their shape. It only rejects inverted
upper/lower anchors at shared indexes. No slope or width acceptance threshold
is introduced. A supplied label remains a supplied label after evaluation.

`BoundaryObservation` represents one distinct relevant event against these
particular boundaries. Its `index` is when the stated evidence is known,
inside the selected segment. The caller must not backdate a resolved result
to its initial touch, split one prolonged attempt into repeated events, or
reuse evidence after changing boundaries without reassessing it.

| External outcome | Counts as a relevant reaction? | Counts as an unsuccessful attempt? |
| --- | --- | --- |
| `TOUCH` | No | No |
| `REACTION` | Yes | No |
| `UNSUCCESSFUL_ATTEMPT` | Yes | Yes, on the specified boundary |
| `UNRESOLVED` | No | No |
| `SUCCESSFUL_ATTEMPT` | No | No; overall lifecycle judgment is unresolved |

A reaction is not proof of failure. A touch, wick crossing, return inside,
close or Chapter 2 BMS/SMS result is not automatically relabeled as an
unsuccessful Chapter 3 attempt. The course summary supplies no independent
mathematical failure test. **The evaluator verifies annotation counts, not the
truth of the externally supplied failure judgments.**

As verified in slides 8–10 and the transcript, a near-miss or a false penetration
may be explicitly annotated `UNSUCCESSFUL_ATTEMPT` by an external observer.
This does not require exact contact, and does not approve any automatic
near-miss distance, crossing/return rule or false-breakout classifier. Raw
price geometry is not an input to this component. The transcript describes
these as validations, without defining a numerical acceptance distance or a
complete mathematical false-break criterion.

The caller is responsible for establishing relevance and independence. The
minimum two-boundary requirement is supported by the directly inspected
examples in slides 8–9. These illustrations do not establish an exhaustive
algorithm for mandatory alternation, contact tolerance, lookback or unique
three-event ordering. Nonalternating inputs still require external relevance
and independence judgments; they are not claimed to appear in the slides.

Engineering input restrictions, not additional course discoveries:

- Anchor and observation indexes must lie inside the segment.
- Anchors and observations must be strictly chronological; input is never sorted.
- Only one distinct event per observation index is supported. Duplicate events,
  contradictory labels at the same index and same-candle upper/lower events
  are rejected. This conservative API cannot encode intrabar event order.
- Known enum values are required. Empty boundaries and nonfinite prices are invalid.
- Inputs are immutable snapshots; sequences are copied to tuples.
- A dated annotation cannot precede any supplied anchor or known outcome.
  Omitting the date leaves availability unknown; it does not date the result
  at the analyzed segment's start, end or third reaction.

## Formation evaluation

`evaluate_range_formation(context)` returns its exact input context, status,
reaction count, unsuccessful upward-attempt count and unsuccessful
downward-attempt count. Its rules, in order, are:

1. A supplied successful attempt returns `UNRESOLVED`. Lesson 1 does not provide
   the lifecycle rules needed to decide whether the range ended, changed or
   reformed. This conservative engineering status makes no invalidation claim.
2. For `ORDINARY` only, at least two explicit unsuccessful resistance attempts
   and at least two explicit unsuccessful support attempts yield `CONFIRMED`.
3. Otherwise, at least three explicit relevant reactions, including at least
   one resistance reaction and one support reaction, yield `POTENTIAL`.
4. Otherwise return `INSUFFICIENT_EVIDENCE`, never “not a range.”

Three reactions at resistance alone, or support alone, are insufficient even
if every event is externally labeled an unsuccessful attempt. A `TOUCH` on the
other side does not supply the missing reaction. Both alternating examples
verified in slides 8–9 and nonalternating upper–upper–lower / lower–lower–upper
annotations meet this minimum; the latter are permitted by the limited rule,
not presented as additional diagrams seen in the deck.

Sloping and narrow contexts cannot receive `CONFIRMED` through the ordinary
two-plus-two rule. A sufficient reaction count may support `POTENTIAL`,
conditional on the supplied label and evidence; it does not validate that label.

An unknown extra event does not erase already known formation evidence and
cannot add a failure. `CONFIRMED` means the ordinary formation counts are met
conditionally; it does not certify that a range is still active or predict
what an unresolved later event will do. There is no automatic event resolution,
live readiness, retraction, range-boundary discovery or trading decision.

Example, using only externally established failed-attempt outcomes:

```python
from trading.definitions.key_levels import KeyLevelKind as Side
from trading.definitions.market_structure import MarketSegment
from trading.definitions.trading_ranges import (
    BoundaryAnchor, BoundaryObservation, BoundaryOutcome, RangeBoundary,
    TradingRangeContext, TradingRangeType, evaluate_range_formation,
)

failed = BoundaryOutcome.UNSUCCESSFUL_ATTEMPT
context = TradingRangeContext(
    segment=MarketSegment(0, 9),
    range_type=TradingRangeType.ORDINARY,
    upper=RangeBoundary(Side.RESISTANCE, (BoundaryAnchor(0, 110),)),
    lower=RangeBoundary(Side.SUPPORT, (BoundaryAnchor(0, 100),)),
    observations=(
        BoundaryObservation(1, Side.RESISTANCE, failed),
        BoundaryObservation(2, Side.SUPPORT, failed),
        BoundaryObservation(3, Side.RESISTANCE, failed),
        BoundaryObservation(4, Side.SUPPORT, failed),
    ),
    known_at_index=4,  # Caller attests boundaries and all outcomes were known then.
)
result = evaluate_range_formation(context)
# CONFIRMED is conditional on the four supplied distinct failed-attempt labels.
```

## Questions for Lesson 2 and next step

1. What precisely establishes one relevant reaction or distinct unsuccessful
   attempt? Can its evidence and resolution time be specified independently?
2. With slides 8–10 and the full transcript now inspected, what stronger
   ordering/independence rules, if any, should govern reactions beyond the
   illustrated alternating examples and apply to sloping/narrow types?
3. How should multiple body/wick contacts determine or revise boundaries?
4. How are false breakout, successful breakout and range invalidation distinguished?
5. How are contextual doji, “铁丝网”, narrowness and acceptable slope defined
   for each market? In particular, does “超过连续3根” mean strictly more than
   three, despite the transcript also discussing three consecutive doji?
6. What future causal availability, retraction and boundary-version rules are
   needed before these observations can be produced from a live stream?
