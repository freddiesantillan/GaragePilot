import sqlite3
from pathlib import Path

DB_FILE = Path(__file__).with_name("garage.db")

def initialize_database():
    with sqlite3.connect(DB_FILE) as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                message TEXT NOT NULL
            )
        """)

def save_event(timestamp, message):
    with sqlite3.connect(DB_FILE) as connection:
        connection.execute("""
            INSERT INTO events (timestamp, message)
            VALUES (?, ?)
        """, (timestamp, message))