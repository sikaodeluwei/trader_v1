"""Local replay records. Prices and observations always come from the engine."""

from contextlib import closing
import json
import sqlite3
from pathlib import Path

from trading.history import study, retry_allowed
from trading.workflow import evaluate


def _context(snapshot):
    context = {
        name: dict(state=snapshot[name]["state"], structure=snapshot[name]["structure"],
                   review=snapshot[name]["review"],
                   defence_study=snapshot[name].get("study"), swings=[
            p for p in snapshot[name]["short"][-4:]
            if p["index"] >= max(snapshot[name]["gaps"], default=0)
        ])
        for name in ("five", "thirty")
    }
    context["strategy"] = snapshot["strategy"]
    return json.dumps(context)


class Journal:
    def __init__(self, path: Path):
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._connect()) as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS trades (
                    id INTEGER PRIMARY KEY, dataset TEXT NOT NULL, source TEXT NOT NULL,
                    mode TEXT DEFAULT 'Replay', symbol TEXT DEFAULT 'MES', quantity INTEGER DEFAULT 1,
                    side TEXT NOT NULL, entry_bar INTEGER NOT NULL, entry_time TEXT NOT NULL,
                    entry REAL NOT NULL, reason TEXT NOT NULL, entry_context TEXT NOT NULL,
                    exit_bar INTEGER, exit_time TEXT, exit REAL, exit_reason TEXT, exit_context TEXT,
                    points REAL GENERATED ALWAYS AS
                        ((exit - entry) * CASE side WHEN 'long' THEN 1 ELSE -1 END) VIRTUAL
                );
                CREATE UNIQUE INDEX IF NOT EXISTS one_position
                    ON trades(dataset) WHERE exit IS NULL;
                CREATE TABLE IF NOT EXISTS reviews (
                    id INTEGER PRIMARY KEY, dataset TEXT NOT NULL, source TEXT NOT NULL,
                    observed_at TEXT NOT NULL, bar_time TEXT NOT NULL, frame TEXT NOT NULL,
                    layer TEXT NOT NULL, issue TEXT NOT NULL, reason TEXT NOT NULL,
                    detected TEXT NOT NULL
                );
            """)

    def _connect(self):
        db = sqlite3.connect(self.path)
        db.row_factory = sqlite3.Row
        return db

    def history(self):
        with closing(self._connect()) as db:
            return dict(trades=[dict(r) for r in db.execute("SELECT * FROM trades ORDER BY id DESC")],
                        reviews=[dict(r) for r in db.execute("SELECT * FROM reviews ORDER BY id DESC")])

    def record(self, snapshot, request, *, replay=None):
        action = request.get("action")
        if snapshot["instrument"] != "MES" and action not in ("review", "strategy"):
            raise ValueError("Historical MNQ is for feature reviews only.")
        reason = request.get("reason")
        if not isinstance(reason, str) or not 1 <= len(reason.strip()) <= 500:
            raise ValueError("Add a reason of up to 500 characters.")
        reason = reason.strip()
        dataset = snapshot["dataset"]
        if request.get("dataset") != dataset:
            raise ValueError("Data changed. Reload before recording.")
        at = snapshot["as_of"]
        bar = snapshot["cursor"]
        price = snapshot["five"]["bars"][-1]["close"]
        with closing(self._connect()) as db, db:
            if action in ("long", "short"):
                if bar == snapshot["total"]:
                    raise ValueError("No later bar is available to close this trade.")
                try:
                    db.execute("""INSERT INTO trades
                        (dataset,source,side,entry_bar,entry_time,entry,reason,entry_context)
                        VALUES (?,?,?,?,?,?,?,?)""",
                        (dataset, snapshot["source"], action, bar, at, price, reason, _context(snapshot)))
                except sqlite3.IntegrityError as error:
                    raise ValueError("A replay trade is already open.") from error
            elif action == "close":
                trade = request.get("id")
                if type(trade) is not int or db.execute("""UPDATE trades SET
                        exit_bar=?, exit_time=?, exit=?, exit_reason=?, exit_context=?
                        WHERE id=? AND dataset=? AND exit IS NULL AND entry_bar < ?""",
                        (bar, at, price, reason, _context(snapshot), trade, dataset, bar)).rowcount != 1:
                    raise ValueError("Close an open trade on a later bar.")
            elif action in ("strategy", "simulate"):
                answers = request.get("answers")
                if not snapshot["strategy"].get("parent") or not isinstance(answers, dict):
                    raise ValueError("Select a parent move and assess this close.")
                decision = evaluate(snapshot["five"], snapshot["thirty"],
                                    snapshot["strategy"].get("selection"), answers,
                                    request.get("max_points"))
                verdict, explanation = decision["status"], decision["reason"]
                detected = dict(strategy=snapshot["strategy"], answers=answers,
                                workflow=decision, explanation=explanation, cursor=bar)
                if snapshot.get("assisted"):
                    detected["assisted"] = snapshot["assisted"]
                if action == "simulate":
                    if (verdict != "candidate" or replay is None or replay.dataset != dataset
                            or bar >= len(replay.bars)):
                        raise ValueError("A qualified MES setup and a later bar are required.")
                    db.execute("BEGIN IMMEDIATE")
                    prior = []
                    for record in db.execute(
                            "SELECT detected FROM reviews WHERE dataset=? AND layer='strategy'", (dataset,)):
                        case = json.loads(record["detected"]).get("simulation")
                        if not case:
                            continue
                        if case["end_cursor"] > bar or case["cursor"] >= bar:
                            raise ValueError("Advance past the previous strategy simulation.")
                        if case["setup"] == decision["setup"] and "fill" in case:
                            prior.append(case)
                    if prior and not (len(prior) == 1 and prior[0]["outcome"] == "stop"
                                      and retry_allowed(prior[0], decision)):
                        raise ValueError("This setup has no fresh retry available.")
                    def readings():
                        yield dict(cursor=bar, workflow=decision)
                        for i in range(bar+1, len(replay.bars)+1):
                            yield dict(cursor=i, workflow={"status": "wait"})
                    case, = study(replay.bars, readings(), None)
                    case["attempt"] = "retry" if prior else "first"
                    detected["simulation"] = case
                db.execute("""INSERT INTO reviews
                    (dataset,source,observed_at,bar_time,frame,layer,issue,reason,detected)
                    VALUES (?,?,?,?,?,?,?,?,?)""",
                    (dataset, snapshot["source"], at, snapshot["five"]["bars"][-1]["time"],
                     "five", "strategy", verdict, reason, json.dumps(detected)))
            elif action == "review":
                frame, layer = request.get("frame"), request.get("layer")
                index, issue = request.get("index"), request.get("issue")
                judgment = layer == "review"
                issues = ("Supported", "Rejected", "Unclear") if judgment else ("Missed", "Incorrect")
                if (frame not in ("five", "thirty") or layer not in
                        ("isolated", "short", "medium", "long", "candle", "indicators", "zones", "review")
                        or issue not in issues or type(index) is not int
                        or not 0 <= index < len(snapshot[frame]["bars"])):
                    raise ValueError("Select a visible candle and feature.")
                matches = [p for p in snapshot[frame][layer] if p["index"] == index]
                if judgment:
                    matches = [p for p in matches if p["topic"] == request.get("topic")
                               and p.get("level") == request.get("level")
                               and p.get("direction") == request.get("direction")]
                    if len(matches) != 1:
                        raise ValueError("Choose an open question at the current close.")
                    matches[0] = dict(matches[0], context={name: snapshot[name]["state"]
                                                          for name in ("five", "thirty")})
                db.execute("""INSERT INTO reviews
                    (dataset,source,observed_at,bar_time,frame,layer,issue,reason,detected)
                    VALUES (?,?,?,?,?,?,?,?,?)""",
                    (dataset, snapshot["source"], at, snapshot[frame]["bars"][index]["time"],
                     frame, layer, issue, reason, json.dumps(matches)))
            else:
                raise ValueError("Unknown journal action.")
