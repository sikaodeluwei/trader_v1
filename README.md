# Trader V1

Learn the instructor's method, check whether the software recognises features on unseen examples, and eventually evaluate an automated MES strategy after costs. The current application is a **local replay and review tool**. No login, payment, broker, remote service or model key is needed.

## Run the website

From the repository root with Python 3.12 or later, run `python -m trading.web`. Open [the local website](http://127.0.0.1:8765/). Stop it with Ctrl+C. The default session uses invented MES prices to practise the workflow.

To replay your own local five-minute MES history, run `python -m trading.web --csv private-data/mes.csv`. Supply completed bars from one contract, in chronological order, with columns `timestamp,open,high,low,close`. Use ISO timestamps with a timezone offset for the **start** of each bar and quarter-point prices. The file itself must identify the correct market to you. The loader cannot verify the instrument or distinguish another interval that happens to fall on five-minute boundaries.

1. Step forward one five-minute candle, play or scrub. The 30m view uses only completed half-hours. Times display in UTC. Gold dashed separators mark gaps. Each uninterrupted sequence is analysed separately.
2. Toggle isolated points and short, medium or long swings. Click a candle, then **Flag feature** to save a missed or incorrect observation. Review notes are visible to you and separate from hidden test annotations.
3. Enter a reason to simulate one MES long or short at the current five-minute close. Advance at least one bar and record the exit reason. **Journal** keeps every open and closed trade, including losses and flat exits. Gross points exclude costs, latency and slippage. Replay outcomes cannot prove profitability.
4. Restart with the same data to reopen a position at its entry. A changed file creates a separate replay. The SQLite journal defaults to `~/.trader-v1/journal.sqlite3` outside the repository. Use `--db` to choose a different private location. Keep recordings, exports, journals and credentials out of Git.

## Inspect historical features

To review a private [NinjaTrader minute export](https://static.ninjatrader.com/support/helpGuides/nt8/exporting.htm), run `python -m trading.web --mnq-history "private-data/MNQ 09-26.Last.txt" --port 8767` with the actual path to an MNQ Last file. Open [MNQ feature review](http://127.0.0.1:8767/). This mode accepts feature flags and blocks trade records. It assumes UTC end-of-minute stamps and groups only five consecutive minutes into each bar.

- Hover or click either chart panel to inspect the same bar. Select **Engulfing** for body patterns, **Open gaps** for remaining price intervals or **EMA** for the 21/55/144 averages. Append `?cursor=210` to the local replay URL to revisit a specific number of completed five-minute bars on the same dataset.
- Pin an **Isolated** high or low to trace its level from the confirming bar to its first strict crossing or the end of uninterrupted observations. The inspector distinguishes a wick crossing, a close beyond and up to three later closes. A newer swing leaves older unbroken levels under observation.
- On the MACD panel, blue is DIF and orange is DEA. A dot shows a crossover. Purple highlights weaker DIF, peak or area across two completed runs with a new price extreme. Pin the dot to circle the price and DIF extremes separately. Either point may be outside the visible window. These are candidate comparisons.
- Select **Short**, **Medium** or **Long** under swing review to inspect the current chart reading. The preceding opposite pivot is the candidate leg's provisional creator. A break of that pivot is a possible shift in structure (SMS). A break of the prior trend extreme following a counter-turn is a possible continuation (BMS). No entry or reversal decision is automatic.
- Pin the start candle of a move, open **Final defence · Episode 252** and choose **Track rise** or **Track fall**. D marks the latest confirmed medium low or high respectively, using the project's [Chapter 2 rules](docs/course-review/chapter-2.md). The study waits for an eligible pivot and reports raw crossings only. Switching timeframes, moving before the start or crossing a data gap clears the selection. See the [lesson notes](docs/course-review/strategy-aids.md) for the differences from the instructor's examples.

See the [supporting lesson review](docs/course-review/strategy-aids.md) for timestamps, implementation assumptions and open questions.

## Review candidates

- **Ranges & channels** draws amber range edges and blue channel edges through alternating isolated turns. The current chart can support both readings. The text below the chart shows the projected limits and the evidence at the replay close.
- Choose a swing level to see pullback distance, duration and confirmed counter-turns. An enclosing correction can coexist with a smaller trend. A reversal reading lists the shift, failed retest and new opposing pivot at one level.
- **Signal tests** shows dots for possible signal candles and plus signs for aligned closes beyond a tested extreme. Inspect a bar to see the same-bar or next-bar result, including failed, delayed and wick-only tests. These marks do not authorise a trade.
- Open **Needs judgment** at the replay close. Choose **Assess**, record Supported, Rejected or Unclear and give a reason. The journal saves the engine evidence and timeframe context with that assessment. Rewind to assess an earlier close. Human assessments leave the detector unchanged. The open questions are also available in each snapshot's `review` list for future AI review. No external model runs.

## Replay the instructor's strategy

The [Episodes 278–279 checklist](docs/course-review/strategy-278-279.md) starts on 30m. The strategy panel explains the first blocker at the current close. **Next parent review** moves through the closes requiring judgment in an attached scan. **Review decision** and **Check decision** reveal each stage in order. Blank answers leave questions open. A reviewed parent can still produce no entry. A new close gets a fresh assessment.

Open **MACD and momentum** on either reached chart to inspect the selected move. The 30m panel also compares whole clock hours inside that move. Later DIF readings, confirmed price and indicator extremes, and the inputs to the strength estimate appear separately. **Next unresolved in study** jumps to a judgment still open after applying the study's offline notes. The private journal stays separate from that queue.

The strategy panel distinguishes detected readings from saved judgments. **Use suggestion** fills one field for review. **Check decision** recalculates the reached stages. A chart-relative scale reading of “current” still needs acceptance. Compare the short and medium swing lines when the correction form is unclear. To reopen a selected interval, append `?cursor=1758&parent=1&trend=195,290` to the corresponding replay address. The cursor counts closed 5m bars and the two inclusive 30m indices start at zero. These indices depend on the dataset.

1. Define the move. Review its origin, direction, phase, strength estimate, scale, medium defence and first counter-move. Watch ends the decision.
2. On 5m, check the correction from the turn, its phase, strength, relative scale, defence and evidence of ending. Where confirmation is required, a reviewer cannot supply missing chart evidence.
3. Check the signal class and shape, the strength of the same-bar engulf or next-bar entry, and location on both charts. The two illustrated combinations and unresolved cases are described in the lesson notes.
4. Choose signal wick or parent defence and supply a maximum planned risk in points for one unit. T1 is the prior extreme. T2 is a projection. **Save assessment** only records a decision. **Simulate 1 MES and save** explicitly reveals later prices, rechecks risk at the next open and records the outcome in Journal. A gap can exceed planned risk. Unresolved cases stay unpriced. Manual practice is independent.

**Raw features** includes the diagnostic signal tests, unapproved price references and legacy notes. **Strategy legs** shades the chosen legs and marks the reviewed stop and T1 when available. Opening raw features can display diagnostic lines for comparison.

To scan history once and attach the result to the website, use a new private directory for each run. For example in PowerShell

```powershell
$study = Join-Path $HOME ".trader-v1/studies/mnq-01"
python -m trading.history --mnq-history "private-data/MNQ 09-26.Last.txt" --out "$study"
python -m trading.web --mnq-history "private-data/MNQ 09-26.Last.txt" --study "$study" --port 8767
```

For MES use `--csv private-data/mes.csv` in both commands. **Next trigger** jumps to the next raw trigger without showing its outcome. Restrict it to a parent estimate of at least five with a confirmed medium defence using the checkbox below it. Read the correction panel for an internal break, the medium defence and the next closed bars. Check the signal's overlap, entry body and nearest unbroken level before T1. **Strategy legs** marks that level in amber.

**Study** reveals later prices. The automatic counts and the results with offline judgments appear separately. The two diagnostic comparisons track unreviewed raw triggers, with and without a minimum parent estimate and defence. Both ignore the strategy verdict. All outcomes exclude costs. Use a new study directory after changing methods.

The private directory holds each close in `decisions.jsonl`, qualified simulations in `strategy.json`, raw diagnostic cases in `study.json` and `parent-checks.json`, and totals in `summary.json`. Each row's `workflow` is the automatic decision. Optional `assisted` contains the reviewed decision. The older top-level trigger fields support feature comparisons. Keep private files outside Git.

### Offline strategy judgments

Use `python -m trading.ai_review --csv private-data/mes.csv --study "$study" --workflow --out "$study/open.jsonl"` to export open questions with only the reached charts. For historical MNQ use the same `--mnq-history` argument as in the scan. Each packet has an evidence key, permitted choices and earlier answers. A reviewer may leave answers out. Save a private JSON file with the dataset ID from the summary, reviewer, disclosure and a reviews array. Each review contains cursor, key, answers and reason. Include the earlier answers when continuing a review. Use a separate file for the original trigger notes described below.

Pass `--judgments` and that file to a fresh history run. The website displays matching judgments and the unassisted reason. Only verified matches for the exact dataset, close and automatic move can affect the reviewed reading. The reviewer cannot set prices, grades, protection or size. For a reviewed MES batch simulation, also supply `--protection` with either `"Signal wick"` or `"Parent defence"` and `--max-points` with your planned per-unit limit. Batch results remain in the study directory. MNQ stays review-only.

### Compare parent history across sessions

Both instructor examples span trading days. The default replay resets at every gap. An optional `--closures` JSON file lets the 30m chart keep its history over listed breaks. Each row contains two timezone-aware timestamps for the first absent bar and the reopening bar. For example, the following interval matches one break in the local MNQ export.

```json
[["2026-06-22T21:00:00+00:00", "2026-06-22T22:00:00+00:00"]]
```

Check the market hours and timestamps for your specific export. Supply the same file to `trading.history`, `trading.web` and `trading.ai_review`. Use a fresh study directory. The closure list changes the dataset identity. Blue dashed lines identify listed closures on 30m. Other gaps still reset the parent. The turning wick must be in the current execution session. The 5m chart and fill simulation still stop across all gaps. No prices are interpolated.

See the [recording comparison](docs/course-review/strategy-278-279.md#chart-comparison-against-the-recordings) for the turn patterns and the limits of the evidence.

## Define the parent move

Automatic mode follows the uninterrupted directional swings on 30m and anchors the move at its price extremes. Zoom and the number of candles on screen have no effect on the strategy. Choose **Define trend** to mark a different interval. Click its first and last completed 30m candles, then switch to 5m to inspect the opposing move. The lower wick comes first in a rise, the upper wick first in a decline. If both extremes occur on one candle the interval is ambiguous.

The selected endpoints stay fixed as you step forward. A new extreme resets the pullback. Rewinding before the selected interval is complete or crossing a data gap restores automatic mode. **Use automatic** returns to the automatic study and its matching AI notes. Saved assessments retain the chosen interval. Open **Why this parent score?** to see the score components, defence and indicator availability. The former four-swing method appears only as a comparison. Regenerate historical studies in a fresh directory when changing methods.

## Compare offline AI reviews

When the attached study has matching AI notes, select **Only triggers with AI review** and **Next trigger**. Assess the chart yourself before opening **Reveal AI review**. Your latest saved assessment appears alongside the note. A new close hides the note again. The review covers the correction and entry separately. It cannot fill in the form, change prices, authorize a trade or affect historical results. The website calls no model service.

To prepare a new batch with the same source and study directory, use an unused private output path.

```powershell
python -m trading.ai_review --mnq-history "private-data/MNQ 09-26.Last.txt" --study "$study" --out "$study/questions.jsonl"
```

Each line contains one unresolved trigger, the two charts up to that close, the rule evidence, the question and allowed labels. Keep these private. Give the reviewer one case at a time without study results. Save responses separately in `ai-reviews.json` in the study directory and restart the website. Use the dataset ID from `summary.json` and the cursor and evidence key from each question. For example

```json
{
  "dataset": "<dataset ID>",
  "reviewer": "<model name>",
  "disclosure": "<what the reviewer saw, including prior exposure to outcomes>",
  "reviews": [
    {
      "cursor": 1,
      "key": "<evidence key>",
      "correction_end": "unclear",
      "entry_quality": "mixed",
      "reason": "The rebound stalled beneath a prior high.",
      "uncertainty": "There is no close through the correction defence yet."
    }
  ]
}
```

The key checks that the chart evidence still matches. It cannot verify authorship or prove the review was blind. Use fresh examples for any accuracy evaluation.

## Optional read-only MES monitor

Use only a NinjaTrader 8 chart whose data agreement permits personal local analysis. The [simulator trial](https://ninjatrader.com/trading-platform/trading-simulator/) is time-limited. The monitor cannot grant data access, start a trial, verify the subscription or place trades.

1. Copy [MesChart.cs](integrations/ninjatrader/MesChart.cs) into the NinjaTrader 8 user folder under `bin/Custom/Indicators`. In NinjaScript Editor compile with F5. Add **MesChart** to a single dated MES chart set to **5 Minute**, **Last**, **On bar close**. Use standard candles and a few sessions of history.
2. Run `python -m trading.web --ninjatrader 03-27 --port 8766` from the repository root. Match the expiry to the chart. Open [Chart monitor](http://127.0.0.1:8766/). Keep replay separate on port 8765.
3. Compare two successive closes against the chart during an active session. [NinjaTrader timestamps the end of a bar](https://static.ninjatrader.com/support/helpGuides/nt8/how_bars_are_built.htm). The indicator converts the configured chart time to UTC and subtracts five minutes for the bar start. The website clock above the chart shows the close.

The indicator writes the chart's initial history and replaces a private file at `~/.trader-v1/MES-MM-YY.csv` after each close. Reserve that filename for this indicator. The website checks every five seconds. A last close at least five minutes old is marked stale, including during breaks. An up-to-date timestamp alone cannot prove that data is real-time. With missing or invalid input the monitor waits and never substitutes synthetic prices. Remove the indicator to stop new writes. The last file remains on disk.

## What to check

Run `python -m pytest -q tests` with pytest installed. Compare the detector's outputs against independently marked examples. Check missing features, extra features, the structural level and when the evidence first became available. Some course functions currently evaluate annotations supplied by the caller. Those functions still need independent detectors.

- [Project structure and development stages](docs/PROJECT_OVERVIEW.md)
- [Course review and remaining questions](docs/course-review/README.md)
- [Instructor's strategy and alternative entry](docs/course-review/strategy-278-279.md)
- [Terminology](CONTEXT.md) and [recognition decision](docs/adr/0001-feature-recognition-and-replay.md)
- [Historical MNQ checkpoint before cleanup](https://github.com/sikaodeluwei/trader_v1/tree/fe3d32ebbeb98006887b2c1697957b590ea38b67)
