# Chapter 6 · Pullbacks (回调结构)

## 6.1 · What is correcting?

At 03:45 and 06:25–06:55 identify the move being corrected before boxing the retracement. The fourth, larger box is a useful test. Changing from the whole rise to the marked B leg changes the relevant defence. At 08:25–09:55 the stair-step example describes a pause or giveback as normal within a trend. An uninterrupted advance alone is no guarantee of safety.

At 14:45 the introductory slide associates a shallow correction with small distance **or** short duration, a deep one with large distance **or** long duration. A long, shallow sideways correction can satisfy both descriptions. Keep distance, elapsed time and internal structure separate. At 16:05–16:15 the instructor provisionally considers a pullback, revises its depth as evidence changes, then reconsiders reversal. This is a working interpretation with a defence to monitor.

## 6.2 · One counter-leg

At 02:35–06:25 a simple pullback consists of one counter-leg at the selected level within a defined trend. Smaller swings can exist inside that leg. At 08:15–10:15 on the five-minute gold chart, the supposed second leg may belong to the renewed rise. Inside box 4 an intervening high has not broken the preceding high, so the downward movement can still be read as one leg. Compare the line versions at 12:05 and 14:05. At 15:55–19:45 the instructor rejects searching for pullbacks without an established trend and warns against changing levels mid-example.

## 6.3 · Double doji (DD)

The definition at 02:05 says two or more dojis near the 20-period exponential moving average at the end of a strong trend's pullback. At 05:05 small variants are allowed. The advice at 06:35 favours a clean correction, proximity to EMA20 and similar extremes. The more specific checklist at 15:15–15:35 requires all four conditions.

1. An established directional trend.
2. A cluster close to EMA20.
3. Two through five dojis or accepted variants.
4. A clear breakout with the trend.

At 07:55–08:15 the illustrated bullish trend bar passes the cluster high, mirrored below the low in a decline. The instructor waits for the bar and defers exits. At 09:25–10:55 the third BTC box is crossed out. At 12:25–13:55 compare the later boxes against EMA20. At 15:15–15:35 the instructor excludes clusters inside a complex pullback or congested chop (铁丝网) and discusses excessive distance and dispersed extremes. A run of small candles by itself is insufficient.

**Implementation choice.** [confirms_double_doji](../../trading/definitions/double_doji.py) applies the stricter checklist. The caller identifies the whole cluster, judges the trend and simple pullback, proximity, acceptable variants and clarity of the completed breakout bar. Compare the directional extreme against the whole cluster. The lesson does not quantify “near”, “clean” or “similar”. Exact open/close equality would exclude the illustrated variants. The example does not establish a required closing margin beyond the cluster.

## 6.4 · Complex pullbacks

At 07:45–08:55 several swings can remain a correction of one parent while its defence holds. Look for two counter-legs with an intervening bounce (10:05–11:35), prolonged sideways movement that consumes time with little retracement (13:05–14:25), or a deeper counter-move that develops a recognisable pattern (17:15–19:55). These forms can develop into one another. At 22:45–25:25 the enclosing move changes the interpretation of a large counter-swing. At 27:25–28:15 the instructor ties defence to the move selected and allows ambiguous shapes.

At 18:25–19:05 the instructor explicitly declines to derive entry and exit rules from the complex-pullback category. At 21:05 in 6.2 the exercise asks for the same ten charts with both short and intermediate annotations. Keep those source charts and levels paired when testing this distinction.

## Code comparison

[PullbackContext and evaluate_bms](../../trading/definitions/pullback_structure.py) assess supplied boundaries. The evaluator checks the supplied extreme and then the first qualifying boundary event **after** that extreme. It does not reconstruct all earlier bars between the preceding extreme and the chosen pullback point. Supply a still-valid parent. A later bounce cannot restore a defence already broken. A pullback-only result does not classify simplicity, validate DD or choose a structural level. Losing the defence ends that interpretation. A [shift](../../trading/definitions/sms_structure.py) on a specific level still needs its own evidence.

The project keeps its approved [Chapter 2](chapter-2.md) promotion rules. Do not select a different structural level merely to obtain a single counter-leg. Compare the instructor's [changing flag](chapter-5.md) with the sideways example here before treating a cluster as a simple pullback.
