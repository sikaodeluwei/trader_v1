# Project overview

The first instrument is Micro E-mini S&P 500 futures (MES). Build the local website first and reuse the same analysis in a later app. Keep development at **$0**. The goal is positive net results after trading costs. No result has been established yet.

## Recognition and replay

- `trading/data` reads local observations. `trading/definitions` holds course rules. `trading/analysis` composes features and context without requiring a trading decision.
- `trading/analysis/replay.py` passes only the revealed candles to the existing offline analyser. Each request recomputes the prefix, so very long files may be slow. Zoom controls the visible chart independently of the chosen trend. A 30m candle requires six consecutive five-minute bars starting on the hour or half-hour. An incomplete group stays absent. With no session calendar, even scheduled breaks count as gaps.
- Local structure compares the latest four short-term vertices on each timeframe. Strategy selection follows the directional run or an explicit interval drawn on the 30m chart. The selected wick extremes define the parent and the starting point of the opposing 5m move. Later evidence can simplify earlier vertices. Save what was visible at decision time.
- `trading/strategy.py` combines the two moves and applies the instructor's checklist to reviewed answers. `trading/history.py` records each closed-bar decision and tracks hypothetical T1 outcomes independently of the journal.
- `trading/ai_review.py` exports the evidence for unresolved triggers and reads optional offline AI judgments. The website checks the current chart against each saved note before revealing it. The decision rules, order simulation and journal receive no AI inputs.
- [Supporting videos](course-review/strategy-aids.md) inform the candle, MACD and swing observations. `trading/analysis/technical.py` supplies measurements and `trading/analysis/swing_review.py` proposes local contexts. The MNQ review mode accepts historical feature notes while trade simulation remains MES-only.
- `trading/validation` compares feature outputs with independent annotations. Exercise each detector before using its outputs for a strategy. The retired MNQ collection and publication process remains in Git history. The earlier offline design's 250-bar input cap and checkpoint requirements are superseded.
- `trading/web.py` serves the loopback-only interface. `trading/journal.py` persists review notes and simulated trades independently of the recogniser.

## Later stages

1. Reproduce the [instructor's strategy](course-review/strategy-278-279.md) first. Keep parent and correction origins, direction, phase, strength, scale and defence separate. Distinguish the start of a correction from evidence it has ended. Encode explicit rules. Reserve AI for genuinely subjective questions with recorded evidence and uncertainty. Keep variants separate. Pending lessons must clarify signal bars, trade management, sizing and risk.
2. Prefer Tiger for future MES quotes only if an existing entitlement supplies fresh, authorised real-time API data at zero additional cost. [Tiger's fee guide](https://docs.itigerup.com/docs/fee) treats desktop and OpenAPI quote access separately. No account access has been verified. Never substitute delayed TradingView quotes.
3. Assess [TradingView Paper Trading](https://www.tradingview.com/support/solutions/43000516466-paper-trading-main-functionality/) separately. Check fill timing and the price source against the chosen feed before accepting any paper results. Keep replay, paper and live records distinct. Record every attempted and completed trade with decision evidence, actual fills, costs, exit reasons and results as applicable. Evaluate rule compliance independently of financial outcome.
4. Define stable paper performance with the forthcoming trade maths lessons. Assess net expectancy, drawdown, consistency across market conditions and sample size. No fixed win rate or pass threshold has been selected. Any real-money step requires stable paper evidence and a separate decision by the owner. There is no brokerage or order connection here.

## Implemented course content

### Chapter 1 foundation

#### Candles and ordered price movement

- OHLC candle models, candle side, normalized geometry, and close-location control measurements.
- Ordered intrabar price legs, movement summaries, canonical extreme paths, and normalized extreme-path evidence.
- Integrated `CandleAnalysis` and a flat `CandleFeatures` representation.
- Interpretation of an already-known `CandleType` into its course-defined `Advantage` (`BUYER`, `SELLER`, or `NONE`) and `TrendStatus` (`TREND` or `NON_TREND`).
- Candle color/side remains distinct from advantage; for example, a bullish candle can have seller advantage.
- Automatic classification of a raw candle into one of the 16 `CandleType` values remains deliberately unresolved. `classify_candle()` is unimplemented until the fuzzy course rules can be calibrated responsibly.

#### Isolated points and key levels

- Potential and confirmed isolated highs and lows, including stateful tracking that retains the middle candle's full OHLC for confirmation.
- Strict isolated-point recognition and the approved right-inside-bar deformation path, with recognition basis preserved.
- Replacement by a more-extreme isolated point of the same kind.
- Confirmed isolated highs create resistance; confirmed isolated lows create support. Potential points do not create key levels.

#### Data and calibration foundation

- Original ordered price paths flow through `CandleAnalysis` into regenerated `CandleFeatures`.
- Explicit human/course labels can be stored as JSONL calibration records without inferred labels or persisted derived features.
- Generic timezone-aware price events and intrabar paths, deterministic fixed-time grouping, and historical tick CSV loading.
- Historical OHLC CSV loading for offline closed-candle analysis.

### Chapter 2 market structure

The Chapter 2 implementation follows the [approved project choices for Lessons 5–7](course-review/chapter-2.md). The instructor's creator-break method differs from the strict same-kind promotion used here. The canonical hierarchy is

```text
candles
  -> confirmed isolated points
  -> canonical short-term vertices
  -> canonical medium-term vertices
  -> canonical long-term vertices
```

- Short-term structure maps confirmed isolated points and applies the taught consecutive same-kind and inclusive inside-structure normalization rules while retaining suppressed points separately.
- Medium-term structure is derived only from canonical short-term vertices; suppressed short-term points are not recognition neighbors.
- Long-term structure is derived only from canonical medium-term vertices; suppressed medium-term points are not promoted.
- Structural level (`SHORT`, `MEDIUM`, or `LONG`) and market segment are selected explicitly. Timeframe and structural level are separate concepts.
- Market-state classification reports `UPTREND`, `DOWNTREND`, or `NON_TREND` from sufficient same-level evidence. Insufficient evidence is reported as unavailable rather than reinterpreted as non-trend.
- Pullback/BMS and SMS evaluation use explicit contexts and dense chronological candle observations. Boundary indexes must resolve uniquely to canonical vertices at the selected level.
- Strict wick crossings count; exact touches do not. When an observation crosses competing boundaries, a supplied OHLC-consistent price path resolves the first strict crossing. Without ordered evidence the result remains ambiguous.
- Directional `MEDIUM` and `LONG` segment results may include a `trend_start_anchor`: the earliest relevant canonical short-term vertex inside the selected segment (`LOW` for an uptrend, `HIGH` for a downtrend).
- The trend-start anchor is descriptive context only. It does not become a selected structural point, enter or alter the canonical hierarchy, get promoted upward, or affect market state, BMS, SMS, suppression, or potential-point recognition.

### Chapter 3 Lesson 1: explicit trading-range foundations

- Caller-supplied range type, boundary anchors and distinct boundary-event outcomes.
- Conditional potential-range evidence after three relevant reactions; ordinary
  formation confirmation requires two explicit unsuccessful attempts at each boundary.
- Touches and unresolved events do not establish failures; `NON_TREND` alone does not establish a range.
- No automatic boundary selection, failure judgment, slope/narrowness threshold or range detector.
- This companion domain module leaves Chapter 1/2 analysis and scientific payloads unchanged.

See [the lesson specification](lessons/chapter3-lesson1.md) for source availability,
input semantics, deferred definitions and verification.

### Chapter 3 Lesson 2: trading-range characteristics and interpretation

[Lesson 2](lessons/chapter3-lesson2.md) records direct review of all 27 source
slides and the complete transcript. It documents the six observational
characteristics, the two boundary-drawing principles, geometry revision versus
structural reinterpretation, and the time revised judgments become knowable.
These observations add no mandatory confirmation conditions or detector
parameters. Lesson 1 production behavior and the Chapter 2 checkpoint remain
unchanged; this lesson adds documentation only.

### Chapter 3 Lesson 3: scale on one reference chart

[Lesson 3](lessons/chapter3-lesson3.md) defines a conditional scale assessment
for one explicitly selected range using caller-supplied MACD-line evidence.
The result records its timeframe, measured interval and evidence availability.
The original video also demonstrates absolute-period selection and within-trend
comparison, which remain documented course examples.

### Chapter 3 Lesson 4 · Decisions inside a range

[Lesson 4](course-review/chapter-3.md) connects earlier observations to examples of failed breakouts, decision-time boundaries and order management. Entry, exit and risk policies remain open.

### Chapters 4–9 · Context and conditional assessments

The [course record](course-review/README.md) connects channels and patterns with pullbacks, breakouts, momentum and reversals. The new definitions are standalone offline calculations. They require selected inputs and do not change the canonical structure or drive orders. Only geometric price gaps are detected directly from unlabelled candles in this group.
