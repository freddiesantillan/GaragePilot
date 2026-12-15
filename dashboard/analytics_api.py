import sqlite3
from pathlib import Path
from contextlib import closing
from flask import jsonify

SQL_DIR = Path(__file__).resolve().parents[1] / "analytics" / "sql"

REPORTS = {
    "summary": "01_executive_summary.sql",
    "daily": "02_daily_trends.sql",
    "hourly": "03_peak_hours.sql",
    "adoption": "04_automation_adoption.sql",
    "monthly": "05_monthly_performance.sql",
    "duplicates": "06_duplicate_analysis.sql"
}

def register_analytics(app, get_database):

    @app.get("/api/analytics")
    def analytics_data():

        database = Path(get_database()).resolve()

        with closing(sqlite3.connect(
            database.as_uri() + "?mode=ro",
            uri=True
        )) as db:

            db.row_factory = sqlite3.Row
            db.execute("BEGIN")

            results = {}

            for name, filename in REPORTS.items():
                query = (SQL_DIR / filename).read_text()
                rows = db.execute(query).fetchall()
                results[name] = [dict(row) for row in rows]

        response = jsonify(results)
        response.headers["Cache-Control"] = "no-store"
        return response
