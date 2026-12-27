from datetime import datetime, timedelta, timezone

import pytest

from trading.data.ninjatrader import NinjaChart


def test_follow_new_closes_without_replay_or_silent_fallback(tmp_path):
    chart = NinjaChart(tmp_path, "03-27")
    now = datetime(2026, 12, 28, 1, 30, tzinfo=timezone.utc)
    assert "waiting" in chart.latest(now)
    # NinjaScript writes UTC round-trip timestamps with seven fractional digits.
    lines = ["timestamp,open,high,low,close"] + [
        f"2026-12-28T01:{i:02d}:00.0000000Z,6000,6001,5999,6000.25"
        for i in range(0, 30, 5)
    ]
    chart.path.write_text("\n".join(lines[:-1]), encoding="utf8")
    snapshot = chart.latest(now)
    assert snapshot["stale"] and snapshot["age"] == 300
    assert snapshot["thirty"]["bars"] == []
    chart.path.write_text("\n".join(lines), encoding="utf8")
    latest = chart.latest(now)
    assert latest["following"] and not latest["stale"]
    assert latest["cursor"] == 6
    assert latest["thirty"]["bars"][0]["close"] == 6000.25
    assert chart.latest(now + timedelta(minutes=10))["stale"]
    assert "waiting" in chart.latest(now - timedelta(seconds=1))
    chart.path.write_text("partial", encoding="utf8")
    assert "waiting" in chart.latest(now)
    chart.path.unlink()
    assert "waiting" in chart.latest(now)


def test_monitor_requires_specific_contract(tmp_path):
    with pytest.raises(ValueError):
        NinjaChart(tmp_path, "##-##")
    (tmp_path / "MES-06-27.csv").write_text("another contract", encoding="utf8")
    assert "Waiting for" in NinjaChart(tmp_path, "03-27").latest(datetime.now(timezone.utc))["waiting"]
