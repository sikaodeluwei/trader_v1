"""Run the private, dependency-free MES replay at http://127.0.0.1:8765/."""

import argparse
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from trading.ai_review import assisted, load_reviews, matching_review, load_judgments
from trading.analysis.replay import Replay, example_bars, load_closures
from trading.analysis.swing_review import defence_study
from trading.data.ninjatrader import NinjaChart, mnq_history
from trading.data.ohlc_csv_loader import load_ohlc_market_window
from trading.journal import Journal
from trading.strategy import meets_parent_checks
from trading.workflow import QUESTIONS, evaluate


ASSETS = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
          "/style.css": ("style.css", "text/css")}


def _with_study(snapshot, selection):
    if selection is not None:
        if not isinstance(selection, dict) or selection.get("frame") not in ("five", "thirty"):
            raise ValueError("Select a chart timeframe.")
        frame = snapshot[selection["frame"]]
        frame["study"] = defence_study(frame, selection.get("origin"), selection.get("direction"))
    return snapshot


def _report(replay, directory):
    if isinstance(replay, NinjaChart):
        raise ValueError("Historical studies require a replay.")
    summary = json.loads((directory / "summary.json").read_text(encoding="utf8"))
    if summary["dataset"] != replay.dataset:
        raise ValueError("Study belongs to a different replay.")
    cases = json.loads((directory / "study.json").read_text(encoding="utf8"))
    strategy = (json.loads((directory / "strategy.json").read_text(encoding="utf8"))
                if "workflow" in summary else [])
    screened = json.loads((directory / "parent-checks.json").read_text(encoding="utf8"))
    reviews = {}
    path = directory / "assessments.json"
    if path.exists():
        notes = json.loads(path.read_text(encoding="utf8"))
        if notes["dataset"] != replay.dataset:
            raise ValueError("Assessments belong to a different replay.")
        reviews = {r["cursor"]: r for r in notes["reviews"]}
    pending = []
    unresolved = []
    with (directory / "decisions.jsonl").open(encoding="utf8") as stream:
        def rows():
            for r in map(json.loads, stream):
                if r.get("workflow", {}).get("status") == "review":
                    pending.append(r["cursor"])
                    if (r.get("assisted") or r)["workflow"]["status"] == "review":
                        unresolved.append(r["cursor"])
                if r["status"] == "review":
                    yield r

        triggers = [dict(cursor=r["cursor"], as_of=r["as_of"], bias=r["bias"], setup=r["setup"],
                         macd_comparison=r["parent"]["weaker"] is not None,
                         screen=r["screen"], provisional=r["provisional"], eligible=meets_parent_checks(r),
                         focus=r.get("review_focus"), ending=r["correction"].get("ending"),
                         quality=r.get("quality"), parent_audit=r.get("parent_audit"),
                         review=reviews.get(r["cursor"]))
                    for r in rows()]
    return dict(summary=summary, cases=cases, strategy=strategy, screened=screened,
                triggers=triggers, pending=pending, unresolved=unresolved)


def server(replay: Replay | NinjaChart, journal: Journal, port=8765, study=None):
    report = _report(replay, study) if study else None
    ai_reviews = load_reviews(study, replay.dataset) if study else {}
    path = study / "judgments.json" if study else None
    judgments = load_judgments(path, replay.dataset) if path and path.exists() else {}

    class Handler(BaseHTTPRequestHandler):
        def respond(self, body, status=200, mime="application/json"):
            if mime == "application/json":
                body = json.dumps(body).encode()
            self.send_response(status)
            self.send_header("Content-Type", mime + "; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Security-Policy",
                             "default-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'")
            self.end_headers()
            self.wfile.write(body)

        def local(self, *, landing=False):
            host = f"127.0.0.1:{self.server.server_port}"
            return (self.headers.get("Host") == host
                    and self.headers.get("Origin", "http://" + host) == "http://" + host
                    and (landing or self.headers.get("Sec-Fetch-Site") in (None, "same-origin", "none")))

        def do_GET(self):
            url = urlsplit(self.path)
            if not self.local(landing=url.path == "/"):
                return self.send_error(403)
            if url.path in ASSETS:
                name, mime = ASSETS[url.path]
                return self.respond((Path(__file__).parent / "static" / name).read_bytes(), mime=mime)
            if url.path == "/journal":
                return self.respond(journal.history())
            if url.path == "/questions":
                return self.respond(QUESTIONS)
            if url.path == "/study" and report is not None:
                return self.respond(report)
            if url.path in ("/next-trigger", "/next-review") and report is not None:
                params = parse_qs(url.query)
                try:
                    cursor = int(params.get("cursor", [""])[0])
                except ValueError:
                    return self.respond({"error": "Expected a replay cursor."}, 400)
                if url.path == "/next-review":
                    queue = "unresolved" if params.get("open") == ["1"] else "pending"
                    return self.respond(next((i for i in report[queue] if i > cursor), None))
                filtered = params.get("parent") == ["1"]
                with_ai = params.get("ai") == ["1"]
                for row in report["triggers"]:
                    i = row["cursor"]
                    if i <= cursor or (filtered and not row["eligible"]):
                        continue
                    if with_ai and (i not in ai_reviews or not matching_review(replay.snapshot(i), ai_reviews)):
                        continue
                    return self.respond(i)
                return self.respond(None)
            if url.path == "/snapshot":
                if isinstance(replay, NinjaChart):
                    return self.respond(replay.latest(datetime.now(timezone.utc)))
                try:
                    params = parse_qs(url.query)
                    cursor = int(params.get("cursor", [min(210, len(replay.bars))])[0])
                    selection = json.loads(params["study"][0]) if "study" in params else None
                    trend = json.loads(params["trend"][0]) if "trend" in params else None
                    snapshot = _with_study(replay.snapshot(cursor, trend), selection)
                    snapshot["history_available"] = report is not None and trend is None
                    snapshot["has_ai_reviews"] = bool(ai_reviews) and trend is None
                    snapshot["ai_review"] = matching_review(snapshot, ai_reviews)
                    snapshot["assisted"] = assisted(snapshot, judgments, cursor)
                    return self.respond(snapshot)
                except ValueError as error:
                    return self.respond({"error": str(error)}, 400)
            self.send_error(404)

        def do_POST(self):
            if isinstance(replay, NinjaChart):
                return self.respond({"error": "Chart monitoring is read-only."}, 403)
            if (not self.local() or self.path not in ("/journal", "/evaluate")
                    or self.headers.get_content_type() != "application/json"):
                return self.send_error(403)
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= 8192:
                    raise ValueError("Invalid request size.")
                request = json.loads(self.rfile.read(size))
                if not isinstance(request, dict):
                    raise ValueError("Expected a journal record.")
                snapshot = _with_study(replay.snapshot(request.get("cursor"), request.get("trend")),
                                       request.get("study"))
                if self.path == "/evaluate":
                    if request.get("dataset") != replay.dataset:
                        raise ValueError("Data changed. Reload before reviewing.")
                    return self.respond(evaluate(snapshot["five"], snapshot["thirty"],
                                                 request.get("trend"), request.get("answers"),
                                                 request.get("max_points")))
                if request.get("action") in ("simulate", "strategy"):
                    snapshot["assisted"] = assisted(snapshot, judgments, snapshot["cursor"])
                journal.record(snapshot, request, replay=replay)
                self.respond(journal.history())
            except ValueError as error:
                self.respond({"error": str(error)}, 400)

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--csv", type=Path, help="Local MES 5m CSV with timezone-aware bar start times")
    source.add_argument("--ninjatrader", metavar="MM-YY", help="Observe a dated MES chart, read-only")
    source.add_argument("--mnq-history", type=Path, help="Review a local MNQ Last minute export")
    parser.add_argument("--closures", type=Path, help="Exact reviewed parent chart closures")
    parser.add_argument("--db", type=Path, default=Path.home() / ".trader-v1" / "journal.sqlite3")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--study", type=Path, help="Attach a matching trading.history directory")
    args = parser.parse_args()
    if args.mnq_history:
        replay = Replay(mnq_history(args.mnq_history), synthetic=False, instrument="MNQ",
                        closures=load_closures(args.closures))
    elif args.ninjatrader:
        if args.closures:
            parser.error("Closure lists apply only to replay files.")
        try:
            replay = NinjaChart(Path.home() / ".trader-v1", args.ninjatrader)
        except ValueError as error:
            parser.error(str(error))
    else:
        bars = (load_ohlc_market_window(args.csv, instrument="MES", timeframe="5m").candles
                if args.csv else example_bars())
        replay = Replay(bars, synthetic=args.csv is None, closures=load_closures(args.closures))
    with server(replay, Journal(args.db), args.port, args.study) as http:
        print(f"{replay.source} at http://127.0.0.1:{http.server_port}/", flush=True)
        http.serve_forever()


if __name__ == "__main__":
    main()
