# Trading System V1

[Course review through Chapter 9 Lesson 4](docs/course-review/README.md) · [Project overview](docs/PROJECT_OVERVIEW.md) · [Glossary](CONTEXT.md)

The goal is a profitable automated system based on the instructor's strategy. This branch provides offline foundations. It has no automated trading strategy, broker connection or demonstrated trading edge.

The review covers 42 numbered lessons. It preserves the approved Chapter 2 structure rules and distinguishes them from the instructor's creator-break method. BMS and SMS use supplied ordered prices when both boundaries break in one observation. With OHLC alone the order remains unknown. Chapter 3 checks explicit range annotations and assesses the relative scale of a supplied range using qualified MACD returns.

Chapters 4–9 add annotated examples of channels, patterns, pullbacks, breakouts, momentum and reversals. The offline definitions check supplied double-doji evidence, score breakout and momentum annotations, and locate unfilled two-bar and three-bar price gaps. Selecting the trend, judging line quality and interpreting the surrounding market still require explicit input.

## Historical Chapter 2 checkpoint

The following result belongs to the preserved Chapter 2 snapshot at `164f438ec9339fff483dd9f0f9ceb486982cc963`. It has not been rerun on this branch.

The scientific result is **COHORT_PASS**: **812/812 comparison groups**, **10/10 windows** and **107/107 explicit contexts** matched, with zero mismatches and independent review C0/I0/M0. The reviewed aggregate report is [here](validation/mnq_5m_successor_v2/scientific_results/comparison_v1/REPORT.md). Identities, source/window hashes and result commitments are in [checkpoint metadata](docs/checkpoints/chapter2-scientific-checkpoint.json). These records preserve the original result without redistributing market data.

## Publication boundary

The Chapter 2 publication is an independent root snapshot of reviewed publication-safe files from local checkpoint `4d57af458d83b6db7bc8c5fe5f6d543fe6899701`. Its Git history deliberately does not include local dataset commits. Raw NinjaTrader exports, historical bars, data-bearing oracle/production/control payloads, actual numeric contexts, native logs, private paths and backups are omitted. Existing older remote branches are not rewritten. No new redistribution license or market-data rights are asserted.

Project source, synthetic tests, specifications, reusable validation tools and successor protocols/profile/calendar are retained. Original engineering plans and private operational evidence remain local. At that snapshot, code and published scientific documents were copied byte-for-byte; the selected final report is unchanged. The publication file inventory records exact hashes and original paths. New README/ignore/public metadata files describe this publication boundary; they do not change any scientific definition or result.

## Development and reproduction

Use Python 3.12 and install `requirements-validation.txt` plus `validation/mnq_5m_successor_v2/requirements-test.txt` for validation tests. Core unit/integration tests use synthetic fixtures. Historical acquisition/checkpoint/reproduction commands may require deliberately withheld private artifacts; their presence on this branch is not a claim that full-cohort reproduction works without those artifacts. Keep any authorized restored data private and verify it against the original hashes.

Run `python -m pytest -q tests` after installing both requirement files. Integration tests that create temporary repositories from the historical Git pin need commit `04a73e1401d44688660b211d9db6918113482856` in the local object database. In a single-branch clone that lacks it, fetch `git fetch origin refs/heads/validation/mnq-5m-hierarchy:refs/remotes/origin/validation/mnq-5m-hierarchy`. This does not change the checked-out branch or merge the histories.

The source profile records upstream origin as **UNVERIFIED**. Live streaming, incremental availability/finality/retractions, automatic segment/creator selection, profitability and strategy behavior remain unproven or outside the preserved checkpoint. Chapter 3 additions on this branch are separate from the unchanged scientific artifacts.

See [project overview](docs/PROJECT_OVERVIEW.md) and `docs/superpowers/specs/` for approved definitions. No merge to main or pull request accompanies this checkpoint.
