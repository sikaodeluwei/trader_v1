# Trader V1

Learn the instructor's method, check whether the software recognises features on unseen examples, and eventually evaluate an automated MES strategy after costs. The current application is a **local replay and review tool**. No login, payment, broker, remote service or model key is needed.

## Run the website

From the repository root with Python 3.12 or later, run `python -m trading.web`. Open [the local website](http://127.0.0.1:8765/). Stop it with Ctrl+C. The default session uses invented MES prices to practise the workflow.

To replay your own local five-minute MES history, run `python -m trading.web --csv private-data/mes.csv`. Supply completed bars from one contract, in chronological order, with columns `timestamp,open,high,low,close`. Use ISO timestamps with a timezone offset for the **start** of each bar and quarter-point prices. The file itself must identify the correct market to you. The loader cannot verify the instrument or distinguish another interval that happens to fall on five-minute boundaries.

1. Step forward one five-minute candle, play or scrub. The 30m view uses only completed half-hours. Times display in UTC. Gold dashed separators mark gaps. Each uninterrupted sequence is analysed separately.
2. Toggle isolated points and short, medium or long swings. Click a candle, then **Flag feature** to save a missed or incorrect observation. Review notes are visible to you and separate from hidden test annotations.
3. Enter a reason to simulate one MES long or short at the current five-minute close. Advance at least one bar and record the exit reason. **Journal** keeps every open and closed trade, including losses and flat exits. Gross points exclude costs, latency and slippage. Replay outcomes cannot prove profitability.
4. Restart with the same data to reopen a position at its entry. A changed file creates a separate replay. The SQLite journal defaults to `~/.trader-v1/journal.sqlite3` outside the repository. Use `--db` to choose a different private location. Keep recordings, exports, journals and credentials out of Git.

## What to check

Run `python -m pytest -q tests` with pytest installed. Compare the detector's outputs against independently marked examples. Check missing features, extra features, the structural level and when the evidence first became available. Some course functions currently evaluate annotations supplied by the caller. Those functions still need independent detectors.

- [Project structure and development stages](docs/PROJECT_OVERVIEW.md)
- [Course review and remaining questions](docs/course-review/README.md)
- [Instructor's strategy and alternative entry](docs/course-review/strategy-278-279.md)
- [Terminology](CONTEXT.md) and [recognition decision](docs/adr/0001-feature-recognition-and-replay.md)
- [Historical MNQ checkpoint before cleanup](https://github.com/sikaodeluwei/trader_v1/tree/fe3d32ebbeb98006887b2c1697957b590ea38b67)
