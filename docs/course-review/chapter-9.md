# Chapter 9 · Reversals (反转)

## 9.1 · A reversal relative to which trend?

At 02:25 and 04:15–06:05 name the trend being tested. A rise can end in a range without establishing a decline. For the instructor's bearish SMS reversal structure, look for a bearish structural shift, failure to make another high and creation of a new low. Mirror the conditions after a decline. At 07:55–08:45 the drawings allow different event orders on **one level**. A lower high alone leaves the test incomplete. At 09:45–11:35 compare the sideways and directional outcomes. A completed pattern still cannot guarantee the next move.

**Inside moves and the Chapter 2 exception.** At 15:15–17:41 the instructor contrasts two methods. Retain internal swings and point 1, the nearer low that created the high, can be broken. Merge the internal swings and the outer point 2 may still hold. At 17:25–17:41 he describes the nearest-creator reading without merging. At 17:41–18:55 he warns against using that break alone as an entry and prioritises the current course over older terminology.

Keep this disagreement visible against [2.5–2.7](chapter-2.md). Our fixed left-anchored treatment and strict promotion by three same-kind points remain in force. Selecting a creator for an SMS context and promoting a vertex to a higher level are different operations. The inner example does not authorise replacing the project's hierarchy with creator-based promotion. Nor is merging internal swings the same decision as recognising an inside candle in Chapter 1.

## 9.2 · Trend-line 1-2-3 and 2B

The opening answer at 00:35 rejects reversal of the marked parent despite the smaller counter-move. At 05:15–09:35 the trend-line 1-2-3 example after a rise has three ingredients.

1. Break the rising trend line effectively.
2. Fail to make a new high.
3. Break the preceding small pullback low.

Mirror these after a decline. The first two conditions can swap order in the example. Drifting sideways through the line is the rejected variant. Do not substitute a trend-line crossing for an SMS through the creator from 9.1.

**The slide and spoken completion test differ.** At 14:25 the bearish 2B slide accelerates into high A, retraces to B, makes a fresh high C and quickly falls back below A. At 16:00–16:20 the instructor explicitly requires price to break the **low that created C**, forming an SMS. At 16:35–16:50 he mirrors the requirement for a fresh low and a break above its creator high. The horizontal lines on the drawings mark these creator levels. Preserve the quick return through A as the failed extension and require the creator break for the complete narrated structure. In a more complex drawing verify which point actually created C.

At 19:05–23:45 the instructor allows overlap with other reversal readings and warns against counting numbers mechanically, treating every 2B as a particular named shape, or ignoring location and level. The exact time limit for “quickly” remains open.

## 9.3 · Major trend reversal

At 03:15–08:25 follow the numbered chart for the transition from bullish to bearish. Look for a break of the rising line or channel, a return to or break of EMA20, a retest near the prior swing high, and subsequent failure of buying pressure with renewed decline. The retest can finish near, above or below the old high. At 05:55–06:05 the instructor points to an actual wick passing a marked level. The later outcome may be a range. At 13:15 he explicitly allows the first three observations to change order.

At 10:55–16:05 compare a smaller reversal aligned with the larger direction and a failed attempt against it. At 18:45–23:55 mirror the drawing for a bearish-to-bullish transition. At 26:25–29:05 review trend selection, the pullback, trend-line placement and where the fourth observation occurs. The fourth marker is not by itself a complete entry policy. A copied slide label or number must be checked against the swing actually marked.

At 18:41–18:56 the bullish example favours separation above EMA20. At 19:41–19:55 marker four breaks the prior high. At 26:40–27:39 the instructor explicitly allows acting before that fourth marker. In a larger uptrend he watches for a pullback after separation and a qualifying signal bar. Check the force of the preceding decline, the line break and whether it was merely sideways. A strong opposing move can defeat the idea. Record the prospective signal separately from later confirmation. The separation from a moving average is a different measurement from either price gap in 8.3.

## 9.4 · Multiple timeframes

At 02:25–06:25 one smaller reversal barely registers in the daily view. Another develops into movement on the larger chart. At 08:05–11:55 identify two common errors, failing to define the trading timeframe and treating the end of a trend as a directional reversal.

At 13:15–17:35 establish the execution timeframe, inspect the larger background, return to the execution chart for reversal evidence and allow disagreement. At 14:21–14:55 the instructor suggests stepping up by about four or five times. For a 15-minute execution chart he checks the hourly and four-hour context and daily key levels. Even an 8–9 point local rise does not override his bearish larger context in that example. These are illustrative chart choices.

At 15:19–16:34 the larger chart supplies the directional premise. The smaller chart supplies a possible signal, such as 1-2-3, a major trend reversal or the shoulder pattern in 5.2. The teacher permits substitutes. A specific strategy still has to say which are acceptable. At 19:25 inspect the four-hour example in the top-down sequence. A later higher-timeframe close must not be used to justify an earlier lower-timeframe decision.

## Code comparison

[evaluate_sms](../../trading/definitions/sms_structure.py) evaluates which supplied boundary breaks first. It does not confirm the full three-condition reversal structure. If the previous extreme breaks first, the old context ends in continuation. A later failed extension such as 2B needs fresh context. Never rewrite the first event. [Segment analysis](../../trading/analysis/segments.py) resolves supplied canonical points at one level. Short, medium and long levels within a chart cannot stand in for three independently aggregated timeframes.

**Synthetic replay of 9.2.** In a rise from 101, take A = 110, B = 105 and C = 111. The existing SMS evaluator reports continuation on the original context when C exceeds A. With B as the creator of C, a subsequent low of 106 is back below A but still gives pullback only. A touch at 105 gives the same result. Only 104 confirms the shift. Reflecting all prices about 100 produces the same sequence in a decline. This checks the boundary component of the example. The evaluator does not decide speed or identify 2B autonomously.

The remaining visual decisions include which move to test, an effective line break, retest proximity and the time allowed for a failed extension. Preserve the original lines and when each observation became knowable.
