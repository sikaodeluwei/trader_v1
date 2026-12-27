# Chapter 4 · Channels (通道)

All three videos were checked against the preliminary transcript notes. Timestamps locate the examples, including a spoken conflict in 4.2 and a line-name correction in 4.3. The 1503 follow-up referenced in 4.2 was not supplied with these lessons.

## 4.1 · Recognising a channel

At 01:31–03:02 the instructor separates parallel, converging and expanding boundaries. Most subsequent examples concern tilted parallel lines. The distinction matters because a parallel pair can also be horizontal. Horizontal examples, even narrow ones, belong with the trading ranges in 3.1.

| Direction | Trend line drawn first | Opposite channel line |
|---|---|---|
| Rising | Lower support through lows | Upper resistance |
| Falling | Upper resistance through highs | Lower support |

The drawing exercise copies the trend line to the other side, then adjusts for multiple meaningful contacts. At 13:38–14:35 the instructor calls for two validations on each side. A move straight through a line without a response does not validate it. At 14:35 the descending example is crossed out. The second supposed defence goes straight through the lower boundary. A line drawn through two prices is insufficient. The visual demonstration copies the slope even though the slide wording could suggest a horizontal line. Do not infer a slope cutoff for converting a tilted range to a channel.

At 05:45–06:13 the slide suggests ten bars or fewer for a microchannel. The instructor immediately points out a longer chart example and explicitly limits the usefulness of that number. Do not reject a channel on bar count alone.

At 10:36 the instructor distinguishes a rising channel inside a decline from one following a rise. Only the former has the background for his bear-flag reading. The bull-flag counterpart is a falling channel inside a rise. Keep the parent segment and its level from Chapter 2 attached to the observation.

## 4.2 · Width, momentum and outcomes

The repeated explanation at 05:15–06:25 associates price and MACD swings progressing together with a narrow channel (窄幅通道). Divergence is associated with a broad channel (宽幅通道). Rescaling the vertical chart axis can change apparent width without changing the observations.

**Audio conflict at 17:25–17:30.** On the BTCUSDT five-minute example the heading identifies a falling microchannel in a rising background. The instructor has just described it as narrow. He then says that without divergence it is broad. The conflicting word is audible. The 05:15 slide, earlier examples and the heading support the opposite reading. Treat the later word as a likely verbal slip. Preserve this example for confirmation from 1503 or 1504. A visual comparison of corresponding swings still requires judgment about which extrema belong together.

At 06:05–06:20 a broad rising channel continues up despite divergence. Retain this as a counterexample. Labelling a channel by its eventual exit would turn the example into a circular test. At 07:55 the broad reversal diagram marks the origin and the full vertical span. At 14:15 the narrow continuation diagram projects a vertical span **from the breakout**. The measurement origin changes the result.

| Question | Evidence needed | Common mistake |
|---|---|---|
| Did price cross a boundary? | Boundary version known at the time, observed price and order of events | Treating a wick crossing as proof of follow-through |
| Did the channel reverse successfully? | Movement opposite the channel through the trend line and onward to the relevant objective | Calling every initial break a reversal |
| Did the channel continue? | Sustained movement with the channel through its opposite line | Calling a failed reversal a false breakout by definition |
| Did a range develop? | New evidence of two-sided behaviour | Forcing the outcome into a direction while the chart is still unresolved |

At 20:25–22:45 broad channels can be interpreted like ranges. A directional narrow channel can represent trend behaviour. An ordinary range and a sloping channel can therefore share features without sharing every rule. The course's frequency claims and bar-count illustrations are untested hypotheses. Its homework asks for four groups of examples and observed outcomes. Count each event once, preserve unresolved cases, and label the setup before revealing the result.

## 4.3 · Interpreting the examples in context

At 02:05–04:35 a true break can be in either direction. A move with the channel can be a genuine breakout and a failed channel reversal simultaneously. The term overshoot (过冲) is reserved here for a failed move through the channel line. A failed move through the trend line has a different label. Both labels require evidence that arrives after the initial crossing.

| Parent move | Channel example emphasized | Interpretation to verify on the chart |
|---|---|---|
| Rising | Narrow rising | Continuation of both the channel and the parent |
| Falling | Narrow falling | Mirrored continuation case |
| Rising | Broad falling | Reversal of the corrective channel, continuation of the parent |
| Falling | Broad rising | Mirrored corrective case |

The lesson first narrows the examples to preferred pairings. At 17:45 it also discusses a counter-directional channel judged narrow. The later example explicitly allows this case, so the four preferred pairings cannot be an exhaustive filter. A channel reversal need not be a parent-trend reversal or an SMS at the parent level.

- **Narrow examples, 07:15–11:15.** Distinguish a location near the trend line, a first signal after a trend-line breach, and a retest after a channel-line break. The lesson references signals to be defined later. Its measured move uses the channel's vertical extent projected from the breakout.
- **Broad examples, 12:25–16:25.** Distinguish the channel-line area, overshoot, and trend-line break with retest. The channel origin is one reference. At 13:55–14:05 a further projection uses the preceding entry leg. The annotation projects the preceding impulse from the breakout. In contrast, the narrow example at 08:55 transfers the vertical height of the channel. Neither measurement is a proof of follow-through.
- **Retest ambiguity, 16:24–16:38.** An example accepts a close approach without an exact touch. The text gives no tolerance. In the falling example it is the upper trend line that is being retested. The instructor corrects the line name in the following explanation.
- **Spike and channel, 18:25–20:25.** The initial impulse and subsequent channel travel in the same direction. An opposite channel is a pullback in this discussion. Record the impulse and the channel start separately.
- **Scope, 22:25 onward.** The instructor still treats trend, key levels and entry signals as parts of a larger method. These examples do not specify a complete executable strategy.

## Implications for the current code

At 10:35–10:50 and 16:45 the slides refer to first or second high/low signals. The teacher explicitly defers their definition. In [3.4 at 11:55](chapter-3.md), weakening progress and failed tests can motivate a management discussion. The channel lesson supplies the lines to inspect but still leaves the precise signal and reduction rule open.

The existing [range model](../../trading/definitions/trading_ranges.py) stores one range type. Reusing that single label would lose the difference between direction, geometry and momentum. Its ordinary-range confirmation counts externally labelled failed attempts. Two reactions at each channel line do not automatically satisfy that contract.

The [range-scale calculation](../../trading/definitions/trading_range_levels.py) measures qualified returns toward zero inside a window. Channel width asks whether corresponding price and MACD swings agree. A near-zero reading alone cannot answer that question. Preserve the existing range-scale result independently.

## Carry forward

Compare the 11:55 overshoot in 4.2 with 3.4 at 10:15. The placement of a line can change the apparent event. Record the original line, the bar at which the excursion was visible and the subsequent evidence that made it a failed break. Do not backdate the failure. A spike and same-direction channel can revisit the channel origin much later, which is a separate observation from the initial breakout.

The 24:45 exercise in 4.2 requests four groups of ten examples. The illustrations in this chapter are teaching material. No outcome percentages have been measured here.
