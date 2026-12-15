import sqlite3
from pathlib import Path

BACKUP = Path.home() / "garagepilot-backups/garage_backup.db"

def migrate(db):
    columns = {
        "event_type": "TEXT",
        "trigger_source": "TEXT",
        "status": "TEXT",
        "previous_state": "TEXT",
        "new_state": "TEXT"
    }

    existing = {
        row[1] for row in db.execute("PRAGMA table_info(events)")
    }

    for column, datatype in columns.items():
        if column not in existing:
            db.execute(
                f"ALTER TABLE events ADD COLUMN {column} {datatype}"
            )
            print(f"Added column: {column}")

    classifications = {
        "Manual open":
            ("open", "manual", "success", "closed", "open"),
        "Manual close":
            ("close", "manual", "success", "open", "closed"),
        "Welcome home. Garage opened.":
            ("open", "simulated_arrival", "success", "closed", "open"),
        "Duplicate arrival ignored.":
            ("arrival", "simulated_arrival", "ignored", None, None),
        "Departure recorded.":
            ("departure", "simulated_departure", "success", None, None),
        "Access denied.":
            ("access_attempt", "guest", "denied", None, None),
        "Already open.":
            (None, None, "ignored", "open", "open"),
        "Already closed.":
            ("close", "manual", "ignored", "closed", "closed")
    }

    for message, values in classifications.items():
        db.execute("""
            UPDATE events
            SET event_type = ?,
                trigger_source = ?,
                status = ?,
                previous_state = ?,
                new_state = ?
            WHERE message = ?
              AND event_type IS NULL
              AND trigger_source IS NULL
              AND status IS NULL
              AND previous_state IS NULL
              AND new_state IS NULL
        """, (*values, message))


def test_migration():
    source = sqlite3.connect(
        BACKUP.as_uri() + "?mode=ro", uri=True
    )
    db = sqlite3.connect(":memory:")
    source.backup(db)
    source.close()

    original = db.execute(
        "SELECT id, timestamp, message FROM events ORDER BY id"
    ).fetchall()

    print("\n--- GaragePilot Migration Test ---")
    print("Original records:", len(original))

    with db:
        db.execute("BEGIN")
        migrate(db)

    preserved = db.execute(
        "SELECT id, timestamp, message FROM events ORDER BY id"
    ).fetchall()

    if original != preserved:
        raise RuntimeError("Historical data changed")

    first_run = db.execute(
        "SELECT * FROM events ORDER BY id"
    ).fetchall()

    with db:
        migrate(db)

    if first_run != db.execute(
        "SELECT * FROM events ORDER BY id"
    ).fetchall():
        raise RuntimeError("Repeat migration changed records")

    print("\n--- Classification Results ---")

    for row in db.execute("""
        SELECT event_type, trigger_source, status, COUNT(*)
        FROM events
        GROUP BY event_type, trigger_source, status
        ORDER BY COUNT(*) DESC
    """):
        print(row)

    integrity = db.execute(
        "PRAGMA integrity_check"
    ).fetchone()[0]

    if integrity != "ok":
        raise RuntimeError(integrity)

    print("\n--- Validation ---")
    print("Records preserved:", len(preserved))
    print("Integrity:", integrity)
    print("Repeat migration: PASSED")
    print("Migration test: SUCCESS")
    print("Live database unchanged.")

    db.close()


if __name__ == "__main__":
    test_migration()
