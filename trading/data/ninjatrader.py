"""Follow a local MesChart snapshot without assuming its data entitlement."""

from datetime import datetime, timedelta, timezone
from pathlib import Path
import re

from trading.analysis.replay import Replay, STEP
from trading.analysis.models import ClosedCandleObservation as Bar
from trading.data.ohlc_csv_loader import load_ohlc_market_window


def mnq_history(path: Path) -> tuple[Bar, ...]:
    """Group a NinjaTrader Last minute export. Only complete UTC buckets count."""
    minute = timedelta(minutes=1)
    previous = None
    group = []
    bars = []
    with path.open(encoding="utf-8-sig") as source:
        for line in source:
            stamp, o, h, low, c, _volume = line.strip().split(";")
            end = datetime.strptime(stamp, "%Y%m%d %H%M%S").replace(tzinfo=timezone.utc)
            if end.second or (previous is not None and end <= previous):
                raise ValueError("Expected increasing UTC minute closes.")
            if previous is None or end - previous != minute or previous.minute % 5 == 0:
                group = []
            group.append(Bar(end - minute, float(o), float(h), float(low), float(c)))
            previous = end
            if end.minute % 5 == 0 and len(group) == 5:
                bars.append(Bar(end - STEP, group[0].open, max(b.high for b in group),
                                min(b.low for b in group), group[-1].close))
    return tuple(bars)


class NinjaChart:
    def __init__(self, directory: Path, expiry: str):
        if not re.fullmatch(r"(03|06|09|12)-[0-9]{2}", expiry):
            raise ValueError("Specify a quarterly MES expiry as MM-YY.")
        self.path = directory / f"MES-{expiry}.csv"
        self.source = f"NinjaTrader MES {expiry}"
        self._cache = (None, None)

    def latest(self, now: datetime):
        try:
            stat = self.path.stat()
            version = (stat.st_mtime_ns, stat.st_size, stat.st_ino)
            previous, snapshot = self._cache
            if version != previous:
                window = load_ohlc_market_window(self.path, instrument="MES", timeframe="5m")
                replay = Replay(window.candles, synthetic=False)
                snapshot = replay.snapshot(len(replay.bars))
                self._cache = (version, snapshot)
        except FileNotFoundError:
            return dict(source=self.source, waiting="Waiting for the MesChart indicator.")
        except (OSError, ValueError):
            return dict(source=self.source, waiting="Cannot read a valid five-minute chart.")
        age = now - datetime.fromisoformat(snapshot["as_of"])
        if age.total_seconds() < 0:
            return dict(source=self.source, waiting="Future bar rejected. Check the chart clock.")
        # A current timestamp alone cannot establish a real-time entitlement.
        return dict(snapshot, source=self.source, following=True, stale=age >= STEP,
                    age=int(age.total_seconds()))
