import json
from dataclasses import replace

import pytest

from trading.analysis.replay import Bar, Replay, STEP, _frame, example_bars
from trading.history import run, study
from trading.journal import Journal
from trading.workflow import QUESTIONS, evaluate
from trading.strategy import ( _break_reading, _ending, _entry_quality, _move, _trend_bounds,
                              inspect_setup, parent_audit, review_focus)
from trading.web import _report


def test_parent_turn_and_opposing_move_are_available_at_the_decision_close():
    bars = example_bars()
    replay = Replay(bars, synthetic=True)
    short = replay.snapshot(108)["strategy"]
    assert short["bias"] == "short" and short["test"]["same_bar"]
    assert short["plan"]["stop"] == bars[107].high
    assert short["plan"]["t1"] == bars[87].low
    s = replay.snapshot(140)["strategy"]
    assert s == Replay(bars[:140], synthetic=True).snapshot(140)["strategy"]
    assert s["bias"] == "long" and not s["test"]["same_bar"]
    assert s["parent"]["end"] == bars[126].timestamp.isoformat()
    assert s["turn"] == bars[131].timestamp.isoformat()
    assert s["correction"]["start"] == s["turn"]
    assert s["correction"]["direction"] == "downtrend"
    assert s["correction"]["end"] == bars[138].timestamp.isoformat()
    assert s["plan"]["stop"] == bars[138].low
    assert s["plan"]["t1"] == bars[131].high
    assert s["plan"]["t2"] == bars[138].low + bars[131].high - min(b.low for b in bars[84:90])
    assert replay.snapshot(139)["strategy"].get("plan") is None
    assert replay.snapshot(152)["strategy"]["status"] == "reassess"


@pytest.mark.parametrize("sign", [1, -1])
def test_automatic_trend_keeps_its_origin_and_obeys_strict_promotion(sign):
    start = example_bars()[0].timestamp
    prices = [10, 7, 11, 5, 13, 8, 15, 10, 17, 11]

    def compare():
        bars = tuple(Bar(start + i*6*STEP, p, p+.25, p-.25, p)
                     for i, p in enumerate(100 + sign*v for v in prices))
        frame = _frame(bars, "30m", "MES")
        assert _trend_bounds(frame, None) == (3, 8, sign)
        selected = _move(frame, 3, 8, sign)
        audit = parent_audit(frame, dict(bias="long" if sign == 1 else "short", parent=selected))
        assert audit["recent"]["defence"] is None
        assert audit["recent"]["start"] == bars[5].timestamp.isoformat()
        assert audit["recent"]["end"] == selected["end"]
        return audit, selected["defence"]

    original, defence = compare()
    assert original["status"] == "inside selection"
    assert defence == 100 + sign*4.75
    prices[1] = 5  # Equal prior extreme blocks both strict promotion and further extension.
    tied, defence = compare()
    assert tied["status"] == "no confirmed medium pivot"
    assert defence is None


def test_explicit_interval_drives_both_charts_before_four_pivots_exist():
    bars = example_bars()
    replay = Replay(bars, synthetic=True)
    assert replay.snapshot(36)["strategy"]["status"] == "watch"
    chosen = replay.snapshot(36, [0, 5])
    s = chosen["strategy"]
    assert len(chosen["thirty"]["short"]) < 4
    assert s["bias"] == "long" and s["status"] == "review"
    assert chosen["parent_audit"]["origin_price"] == min(b.low for b in bars[:36])
    assert s["plan"]["t1"] == max(b.high for b in bars[:36])
    assert s == Replay(bars[:36], synthetic=True).snapshot(36, [0, 5])["strategy"]
    assert replay.snapshot(42, [0, 5])["strategy"]["status"] == "reset"
    short = replay.snapshot(108, [5, 15])["strategy"]
    assert short["bias"] == "short"
    assert short["parent"]["start"] == bars[36].timestamp.isoformat()
    assert short["plan"]["t1"] == min(b.low for b in bars[30:96])


def test_selected_extremes_recompute_projections_and_reject_future_and_gaps():
    bars = example_bars()
    replay = Replay(bars, synthetic=True)
    wide = replay.snapshot(140, [13, 22])["strategy"]
    narrow = replay.snapshot(140, [18, 21])["strategy"]
    assert wide["parent"]["start"] == bars[84].timestamp.isoformat()
    assert narrow["parent"]["start"] == bars[108].timestamp.isoformat()
    assert wide["correction"]["start"] == narrow["correction"]["start"]
    assert wide["correction"]["depth"] < narrow["correction"]["depth"]
    assert wide["plan"]["t2"] - narrow["plan"]["t2"] == 6010 - 5994.25
    for invalid in ([0, 23], [-1, 2], [3, 3], [True, 2], {"low": 0}, [4, 1]):
        with pytest.raises(ValueError, match="completed"):
            replay.snapshot(140, invalid)
    with pytest.raises(ValueError, match="completed"):
        Replay(bars[:12]+bars[18:36], synthetic=True).snapshot(30, [0, 4])
    with pytest.raises(ValueError, match="one 30m candle"):
        outside = replace(bars[0], low=5900, high=6100)
        Replay((outside, *bars[1:12]), synthetic=True).snapshot(12, [0, 1])


def test_prior_ranges_allow_majority_large_bars_and_invalidations_cancel_setup():
    snapshot = Replay(example_bars(), synthetic=True).snapshot(140)
    five, thirty = snapshot["five"], snapshot["thirty"]
    for i in range(15):
        thirty["bars"][i].update(high=2, low=1)
    for i in range(15, 22):
        thirty["bars"][i].update(open=6000, high=6031.5, low=6000, close=6030)
    s = inspect_setup(five, thirty)
    assert s["parent"]["typical_range"] == 1
    assert s["parent"]["components"]["trend"] == 3
    five["bars"][-1]["high"] = s["target"] + .25
    reset = inspect_setup(five, thirty)
    assert reset["status"] == "reset" and "plan" not in reset
    five["gaps"] = [138]
    assert "gap" in inspect_setup(five, thirty)["reason"]


def test_workflow_never_reaches_entry_from_unqualified_charts(monkeypatch):
    import trading.workflow as flow
    r = Replay(example_bars(), synthetic=True)
    calls = []

    def trace(*args, **kwargs):
        calls.append(kwargs.get("through", "trigger"))
        return inspect_setup(*args, **kwargs)

    monkeypatch.setattr(flow, "inspect_setup", trace)
    yes = {k: v[0] for k, v in QUESTIONS.items()}
    for i, reason in [(108, "too weak"), (140, "30m 低1"), (251, "held medium break")]:
        x = r.snapshot(i)
        assert x["strategy"]["plan"]
        calls.clear()
        w = evaluate(x["five"], x["thirty"], answers=yes, max_points=100)
        assert reason in w["reason"] and "plan" not in w
        assert calls == (["parent", "correction"] if i == 251 else ["parent"])
    with pytest.raises(ValueError):
        evaluate(x["five"], x["thirty"], answers=dict(yes, parent_strength="8–10"))


def test_workflow_reveals_only_reached_stages_and_rechecks_risk():
    bars = example_bars()
    x = Replay(bars, synthetic=True).snapshot(151)
    assert x["workflow"] == Replay(bars[:151], synthetic=True).snapshot(151)["workflow"]
    assert x["workflow"]["bias"] == "watch"
    assert x["workflow"]["questions"] == ["parent_phase", "parent_scale"]
    answers = {}
    for stage in ["30m parent", "5m correction", "5m entry", "risk"]:
        w = evaluate(x["five"], x["thirty"], answers=answers)
        assert w["stage"] == stage and w["status"] == "review" and "plan" not in w
        answers.update({key: QUESTIONS[key][0] for key in w["questions"]})
    def check(limit, **changes):
        return evaluate(x["five"], x["thirty"], answers=dict(answers, **changes), max_points=limit)
    assert check(None)["plan"]["quantity"] == 0
    assert check(2)["status"] == "skip"
    assert check(2.25)["status"] == "candidate"
    assert check(2.25)["location"]["5m"]["obstacle"] == 6030
    assert check(2.25, protection="Parent defence")["plan"]["stop"] == 5994.25
    for k, v in [("parent_phase", "Late"), ("correction_scale", "Equal or larger"),
                 ("form", "Complex"), ("entry", "Class three"), ("location", "Unsuitable"),
                 ("signal_quality", "Reject signal"), ("entry_strength", "Weak entry")]:
        assert "plan" not in check(50, **{k:v})
    for bad in (True, -1, float("nan"), float("inf"), "1"):
        with pytest.raises(ValueError):
            check(bad)


def test_simulation_enforces_candidate_and_records_loss_once(tmp_path):
    r = Replay(example_bars(), synthetic=True)
    journal = Journal(tmp_path / "s.db")
    payload = dict(action="simulate", dataset=r.dataset, reason="Synthetic route test",
                   answers={k:v[0] for k,v in QUESTIONS.items()}, max_points=3, stop=0, side="short")
    for i in (108, 140, 251):
        with pytest.raises(ValueError):
            journal.record(r.snapshot(i), payload, replay=r)
    journal.record(r.snapshot(151), payload, replay=r)
    with pytest.raises(ValueError):
        journal.record(r.snapshot(151), payload, replay=r)
    entry, = journal.history()["reviews"]
    case = json.loads(entry["detected"])["simulation"]
    assert case["entry_cursor"] == 152 and case["fill"] == r.bars[151].open
    assert case["outcome"] == "stop" and case["points"] == -2.25
    assert case["plan"]["stop"] == 6016.5
    mnq = Replay(example_bars(), synthetic=False, instrument="MNQ")
    with pytest.raises(ValueError, match="MNQ"):
        journal.record(mnq.snapshot(151), dict(payload, dataset=mnq.dataset), replay=mnq)


def test_mirrored_parent_waits_for_first_high_and_protects_above_short():
    bars = tuple(Bar(b.timestamp, 12000-b.open, 12000-b.low, 12000-b.high, 12000-b.close)
                 for b in example_bars())
    r = Replay(bars, synthetic=True)
    assert "30m 高1" in r.snapshot(140)["workflow"]["reason"]
    x = r.snapshot(151)
    w = evaluate(x["five"], x["thirty"], answers={k: v[0] for k, v in QUESTIONS.items()},
                 max_points=2.25)
    assert w["bias"] == "short" and w["status"] == "candidate"
    p = w["plan"]
    assert p["t2"] < p["t1"] < p["reference"] < p["stop"] == bars[149].high


def test_strategy_journal_derives_verdict_and_prices_without_opening_mnq_trade(tmp_path):
    replay = Replay(example_bars(), synthetic=False, instrument="MNQ")
    journal = Journal(tmp_path / "journal.db")
    request = dict(action="strategy", dataset=replay.dataset, reason="Missing phase",
                   answers=dict.fromkeys(QUESTIONS, ""), issue="Candidate", stop=0)
    with pytest.raises(ValueError):
        journal.record(replay.snapshot(2), request)
    with pytest.raises(ValueError):
        journal.record(replay.snapshot(140), dict(request, answers=dict(request["answers"], form="x")))
    journal.record(replay.snapshot(140), request)
    result = journal.history()
    assert not result["trades"]
    review, = result["reviews"]
    assert review["issue"] == "wait"
    assert "plan" not in json.loads(review["detected"])["workflow"]
    assert json.loads(review["detected"])["strategy"]["plan"]["stop"] == 6024


def _track(bars, signals, bias="long"):
    log = []
    rows = (dict(cursor=i, status="review" if i in signals else "watch",
                 bias=bias, setup="one", parent=dict(estimate=8), correction=dict(turns=1),
                 test=dict(time=b.timestamp.isoformat()),
                 plan=dict(stop=98 if bias == "long" else 102, t1=102 if bias == "long" else 98))
            for i, b in enumerate(bars, 1))
    return study(bars, rows, log.append, diagnostic=True), [r["study"] for r in log if "study" in r]


def test_study_waits_for_next_open_and_allows_only_one_fresh_retry():
    t = example_bars()[0].timestamp
    bars = [Bar(t, 100, 110, 90, 101), Bar(t+STEP, 100, 101, 99, 100),
            Bar(t+2*STEP, 97, 100, 96, 99), Bar(t+3*STEP, 100, 101, 99, 100),
            Bar(t+4*STEP, 101, 102, 100, 102)]
    cases, actions = _track(bars, range(1, 6))
    assert actions == ["first", "already_tracking", "repeat", "retry", "repeat"]
    assert [(c["fill"], c["points"]) for c in cases] == [(100, -3), (101, 1)]
    short, _ = _track(bars, [1], "short")
    assert short[0]["points"] == 2


def test_strategy_rechecks_next_open_and_retries_only_fresh_strong_simple_losses():
    t = example_bars()[0].timestamp
    bars = [Bar(t+i*STEP, 100, 101, 97, 100) for i in range(7)]
    bars[1] = replace(bars[1], open=101)

    def simulate(route):
        rows = [dict(cursor=i+1, workflow=dict(status="candidate", bias="long",
                     route=route, setup="one", signal=b.timestamp.isoformat(),
                     plan=dict(stop=98, t1=102, max_points=2))) for i, b in enumerate(bars)]
        return [(p["cursor"], p["outcome"]) for p in study(bars, rows, None)]

    first = [(1, "skipped_risk"), (2, "stop")]
    assert simulate("intermediate/complex") == first
    assert simulate("strong/simple") == first + [(4, "stop")]


def test_intermediate_route_needs_actual_end_evidence_and_matching_class():
    snap = Replay(example_bars(), synthetic=True).snapshot(251)
    five = snap["five"]
    answers = {k: v[0] for k, v in QUESTIONS.items()}
    answers.update(form="Complex", entry="Class three")

    def decide():
        return evaluate(five, snap["thirty"], answers=answers, max_points=100)

    assert decide()["status"] == "wait"
    correction = snap["strategy"]["correction"]
    extreme = next(i for i,b in enumerate(five["bars"]) if b["time"] == correction["end"])
    # Supply a matching Chapter 9 structure to isolate routing from recognition.
    five["structure"]["short"]["reversal"] = dict(status="pattern", direction="bullish",
                                                  extreme=extreme)
    assert decide()["status"] == "candidate"
    answers["entry"] = "Class one"
    assert decide()["status"] == "skip"


def test_study_does_not_assign_points_to_ambiguous_or_missing_data():
    t = example_bars()[0].timestamp
    start = Bar(t, 100, 101, 99, 100)
    other = replace(start, timestamp=t+STEP)
    for tail, outcome in [([], "end_of_data"), ([replace(other, high=103, low=97)], "unknown_order"),
                          ([replace(other, open=102, high=103)], "skipped_open"),
                          ([other, replace(other, timestamp=t+3*STEP)], "gap")]:
        cases, _ = _track([start, *tail], [1])
        case, = cases
        assert case["outcome"] == outcome and "points" not in case


def test_scan_matches_replay_after_gap_and_reports_only_matching_dataset(tmp_path):
    bars = example_bars()
    prefix = (replace(bars[0], timestamp=bars[0].timestamp-2*STEP),)
    replay = Replay(prefix + bars[:141], synthetic=True)
    folder = tmp_path / "study"
    summary = run(replay, folder)
    report = _report(replay, folder)
    assert [r["cursor"] for r in report["triggers"]] == [109, 111, 141]
    assert summary["decisions"]["review"] == 3
    assert sum(summary["provisional"].values()) == 3
    assert summary["workflow"]["tracked"] == 0 and summary["workflow"]["gross_points"] is None
    assert json.loads((folder/"strategy.json").read_text()) == []
    assert sum(summary["endings"].values()) == 3
    assert sum(summary["review_focus"].values()) == 3
    assert summary["defences"] == {"inside selection": 3}
    assert summary["run_checks"] == {"pass": 1, "fail": 2}
    assert [case["cursor"] for case in report["screened"]] == [141]
    assert summary["parent_checks"]["tracked"] == 1
    assert summary["parent_checks"]["resolved"] == 0
    for case in report["cases"]:
        snapshot = replay.snapshot(case["cursor"])
        assert snapshot["strategy"]["plan"] == case["plan"]
        assert snapshot["strategy"]["parent"] == case["parent"]
        assert snapshot["parent_audit"] == case["parent_audit"]
    with pytest.raises(ValueError, match="different replay"):
        _report(Replay(bars, synthetic=True), folder)
    with pytest.raises(FileExistsError):
        run(replay, folder)


@pytest.mark.parametrize("sign", [1, -1])
def test_break_needs_a_later_close_and_preserves_failed_hold(sign):
    def bar(i, wick, close):
        return dict(time=str(i), close=100 + sign*close,
                    **{("high" if sign == 1 else "low"): 100 + sign*wick})

    bars = [bar(0, 3, 1), bar(1, 0, -1), bar(2, 1, 0), bar(3, 3, 2),
            bar(4, 2, 1), bar(5, 2, 1), bar(6, 2, 1), bar(7, 1, -1), bar(8, 3, 1)]
    readings = [_break_reading(bars[:n], 0, 100, sign) for n in range(2, 10)]
    assert [r["state"] for r in readings] == [
        "intact", "wick only", "closed beyond", "held", "held", "held", "back inside", "recovered"]
    assert readings[2]["first"] == "2" and readings[2]["closed"] == "3"
    assert readings[2]["following"] == []
    assert readings[-1]["following"] == [True, True, True]


def test_inner_break_and_unrelated_reversals_do_not_confirm_the_correction():
    reversal = dict(direction="bullish", extreme=1, status="pattern")
    five = dict(short=[dict(index=1, kind="high", price=103)],
                bars=[{}, {}, {}, dict(time="3", high=104, close=104)],
                structure={"short": {"reversal": reversal}})
    ending = _ending(five, 0, 2, 1, 106)
    assert ending["evidence"] == "Internal break only"
    setup = dict(parent=dict(estimate=6, defence=99),
                 correction=dict(estimate=3, ending=ending), quality=dict(warnings=[]))
    assert review_focus(setup) == "Await end evidence"
    reversal.update(extreme=2, direction="bearish")
    assert not _ending(five, 0, 2, 1, 106)["pattern"]
    reversal.update(direction="bullish")
    setup["correction"]["ending"] = _ending(five, 0, 2, 1, 106)
    assert review_focus(setup) == "Review phase, scale and signal"
    setup["quality"]["warnings"].append("overlap")
    assert review_focus(setup) == "Check entry quality"


def test_signal_overlap_is_distinct_from_entry_body_and_old_levels_can_survive():
    five = dict(gaps=[1], bars=[{}]*5+[dict(close=100)],
                isolated=[dict(index=i, kind="high", price=v)
                          for i, v in enumerate([101, 106, 103, 102])],
                candle=[dict(breaks=[]) for _ in range(6)])
    five["candle"][4].update(geometry=dict(body_ratio=.7), overlap=1)
    five["candle"][5].update(geometry=dict(body_ratio=.4), overlap=.1, breaks=[dict(source=3)])
    q = _entry_quality(five, 4, 1, 110)
    assert (q["signal_body"], q["body"], q["obstacle"]) == (.7, .4, 103)
    assert len(q["warnings"]) == 3
    assert _entry_quality(five, 4, 1, 103)["obstacle"] is None
