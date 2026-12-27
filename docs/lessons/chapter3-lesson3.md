# Chapter 3, Lesson 3 — 如何判断交易区间的级别（1-3-3）

Lesson 3 assesses the scale of an identified range relative to the chart
timeframe. Version 1 evaluates one caller-selected range using supplied
MACD-line evidence. [Lesson 1 formation](chapter3-lesson1.md) and
[Lesson 2 characteristics](chapter3-lesson2.md) retain their existing contracts.

## Original recording

The reviewed source is the complete presented lesson in
`chapter 3 part 3.mp4`
(20:28.454, SHA-256
`239b251dd502958f780f04b77bfec7ab48af926c4ae9ee82871f418e8541bfd7`).
Both streams decoded to the end. The review aligned a local transcription of
the Chinese narration with original frames and chart annotations.

| MP4 time | Course evidence |
| --- | --- |
| 01:19 and 19:49–20:25 | The instructor advises treating the range as a whole and postpones in-range trading and common losses to Lesson 4. |
| 01:46–02:25 | The instructor explicitly postpones explaining how range levels relate to Chapter 2's 周期和级别. |
| 02:43–05:24 | Draw the range first. Identify its time boundaries carefully, excluding the entering and departing legs. Project the same interval onto the MACD panel and examine the line identified in the lesson as blue. The orange line and histogram are excluded. Color is specific to the chart shown. |
| 05:25–08:39 | With a qualified return, a clear shortfall is 较小周期, reaching the zero area is 当前周期, and a clear overshoot is 较大周期. The falling example mirrors the direction from below zero. Around 06:10 the instructor treats a small overshoot as current. |
| 08:40–10:16 | Later zero-axis evidence outside a small BTC box cannot reclassify that box. A wider box is a new selection to assess. |
| 10:17–11:33 | For BTC 20m, the marked returns at 10:49 include a shortfall, a near-zero return, and a clear overshoot. The deepest relevant return controls (回踩最狠的). |
| 11:34–12:43 | Repeated MACD movement above and below zero (缠绕) in a defined box is illustrated as larger. The instructor supplies no mechanical test for identifying that pattern. |
| 12:44–14:18 | The instructor accepts both a slight upward overshoot and a slight downward shortfall as current, while allowing literal readings. No numerical definition of near zero is given. |
| 14:19–15:42 | In the XAUUSD replay, the 1h and 50m views fall short. On 40m the highlighted later touch is outside the selected box. He retains that box and accepts the 35m chart. |
| 15:43–16:42 | For a different XAUUSD box, the 1h view overshoots. He tries longer periods and accepts the 350m chart. |
| 16:43–18:22 | For a defined upward A–B segment on the XAU 1h chart, the instructor ranks the three pictured ranges 1, 3, 2 from largest to smallest. He expects within-trend comparison to be more useful in practice than a precise period search. |

The 35m and 350m examples are instructor judgments for particular boxes. They
do not establish a timeframe ladder, a unique match, or the MACD values for
those charts. This implementation has no course-fixture or platform-parity
claim. Lesson 3 supplies no new formation rule for sloping or narrow ranges.

## Single-chart API

Import `assess_range_scale` and the accompanying records from
`trading.definitions.trading_range_levels`.

- `RangeScaleWindow` identifies the instrument, reference chart timeframe,
  inclusive `start` and `end`, and `boundaries_known_at`. The caller selects a
  finished range and excludes its entry and departure legs. Its final boundaries
  must be known at or after the selected end.
- `MACDSeries` holds one same-instrument, same-timeframe series of timestamped
  finite values. Supply a source and configuration identifier when known.
  Samples must have unique increasing timestamps. A sample's timestamp is its
  market-data evidence time, such as the close of a completed bar. Its
  `available_at` records when that value could actually be used.
- `QualifiedReturn` identifies the timestamp of a relevant return on that
  particular series and range, its approach direction, the qualification's
  `known_at`, the latest market-data instant used to qualify it
  (`evidence_through`), and any explicit zero-axis judgment. The evidence end
  must be between the return timestamp and qualification time. Assessment is
  unavailable if a visible qualification cites movement after the range end.
  Later annotation of the original evidence is allowed. Visible qualifications
  must be chronological and unique per sample. Choosing a return requires
  caller judgment. A global high or low supplies a measurement only.
- `as_of` is the assessment cutoff. Every timestamp must be timezone-aware.
  Instants are normalized to UTC. Only observations with
  `start <= timestamp <= end` and availability at or before the cutoff are
  used. Qualification evidence must also be known by the cutoff. Availability
  after the range end is allowed for evidence from within the range.

The assessment retains the selected window, cutoff, series identity, considered
samples, raw zero relationships, extrema, considered qualifications, and any
controlling returns. Its `known_at` is the latest of the window, sample, and
qualification availability times used in a successful assessment. An unavailable
assessment reports its reason at the requested cutoff.

| Qualified return | Result |
| --- | --- |
| Explicit clear shortfall on the side from which it approached | `SMALLER` |
| Exact zero or an explicit at-or-near-zero judgment, including a near miss or slight overshoot | `CURRENT` |
| Explicit clear overshoot to the opposite side | `LARGER` |
| Missing controlling evidence or judgment, or inconsistent evidence | Unavailable with a reason |

The lowest qualified value controls an approach from above. The highest
qualified value controls an approach from below. Tied controlling observations
are retained when their judgments agree. Across different approach directions,
this implementation uses category precedence (clear overshoot, then zero-area return,
then shortfall). A stronger judgment attached to a shallower return in the same
direction conflicts with deepest-return selection and leaves the assessment
unavailable. A nonzero controlling sample requires an explicit judgment.

### Historical use

`TradingRangeContext` records candle indexes and formation evidence. This
companion uses timestamps because an index alone cannot identify the same
market instant on two charts. Older assessments are immutable snapshots.
Supply a new window and truthful knowledge time when revising its boundaries,
and provide the annotations that were valid at each cutoff. The component
does not infer revision lineage.

Replay depends on the caller supplying the correct MACD line, series
configuration, bar timestamp semantics, evidence completeness, and genuine
availability dates. For example, labeling a bar with its open time while its
MACD value incorporates prices after the range end can contaminate the result.
A value without a documented source or configuration can still be assessed
conditionally. Missing observations or belated annotations recorded with
backdated availability can produce incorrect historical results. Valid data
appended after the window or after the cutoff cannot affect that fixed assessment.

Native MACD calculation, automatic timeframe search, within-trend ranking,
automatic range discovery and near-zero calibration remain deferred. This
component is independent of Chapter 2's structural hierarchy, BMS/SMS,
range formation, and execution.
