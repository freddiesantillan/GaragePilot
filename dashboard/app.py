"""Run from GaragePilot with python -m dashboard.app."""
from datetime import datetime
from pathlib import Path
import sqlite3
from contextlib import closing
from flask import Flask, request, render_template, abort
from simulator.logic import should_open_garage
from analytics.event_classifier import classify_event
from analytics.migrate_events import migrate

from dashboard.analytics_api import register_analytics

app = Flask(__name__)
register_analytics(app, lambda: DB)
DB = Path(__file__).resolve().parents[1] / "simulator" / "garage.db"
OPEN = "Welcome home. Garage opened."

@app.get("/")
def index():
    return render_template("index.html")

@app.route("/api/state", methods=["GET", "POST"])
def state():
    with closing(sqlite3.connect(DB)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY AUTOINCREMENT, timestamp TEXT NOT NULL, message TEXT NOT NULL)")
        columns = {
            row[1] for row in db.execute("PRAGMA table_info(events)")
        }
        required = {
            "event_type", "trigger_source", "status",
            "previous_state", "new_state"
        }
        if not required.issubset(columns):
            migrate(db)

        # Dashboard state is separate from the command-line simulator's memory.
        db.execute("CREATE TABLE IF NOT EXISTS web_state(id INTEGER PRIMARY KEY, opened INTEGER, away INTEGER)")
        db.execute("INSERT OR IGNORE INTO web_state VALUES(1,0,1)")
        opened, away = db.execute("SELECT opened,away FROM web_state WHERE id=1").fetchone()
        if request.method == "POST":
            if request.headers.get("X-GaragePilot") != "simulation":
                abort(403)
            action = request.get_json().get("action")
            previous_opened = opened

            if action == "arrive":
                if should_open_garage(True, away, opened):
                    opened, message = 1, OPEN
                else:
                    message = "Already open." if away else "Duplicate arrival ignored."
                away = 0
            elif action == "guest":
                message = "Access denied."
            elif action == "leave":
                away, message = 1, "Departure recorded."
            elif action in ("open","close"):
                if opened == (action == "open"):
                    message = "Already open." if opened else "Already closed."
                else:
                    opened, message = int(action == "open"), "Manual " + action
            else:
                abort(400)
            db.execute("UPDATE web_state SET opened=?,away=? WHERE id=1",(opened,away))
            classification = classify_event(
                action, previous_opened, opened
            )

            db.execute("""
                INSERT INTO events (
                    timestamp,
                    message,
                    event_type,
                    trigger_source,
                    status,
                    previous_state,
                    new_state
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                datetime.now().isoformat(" ", timespec="seconds"),
                message,
                *classification
            ))
        recent = db.execute("SELECT timestamp,message FROM events ORDER BY id DESC LIMIT 10").fetchall()
        counts = db.execute("SELECT count(*),count(CASE WHEN message IN (?, 'Manual open') THEN 1 END),count(CASE WHEN message='Access denied.' THEN 1 END) FROM events",(OPEN,)).fetchone()
        days = db.execute("SELECT substr(timestamp,1,10), count(*) FROM events GROUP BY 1 ORDER BY 1 DESC LIMIT 30").fetchall()
        return dict(opened=opened, away=away, recent=recent, counts=counts, days=days)

if __name__ == "__main__":
    app.run(host="127.0.0.1",port=5000)
