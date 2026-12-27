"""Follow a local MesChart snapshot without assuming its data entitlement."""

from datetime import datetime
from pathlib import Path
import re

from trading.analysis.replay import Replay, STEP
from trading.data.ohlc_csv_loader import load_ohlc_market_window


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
