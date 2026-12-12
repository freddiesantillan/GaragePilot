import sqlite3
from pathlib import Path

DB_FILE = Path(__file__).with_name("garage.db")

connection = sqlite3.connect(DB_FILE)
cursor = connection.cursor()

cursor.execute("""
    SELECT message, COUNT(*)
    FROM events
    GROUP BY message
    ORDER BY COUNT(*) DESC
""")

results = cursor.fetchall()

print("\n--- GaragePilot Analytics ---\n")

for message, count in results:
    print(f"{message}: {count}")

connection.close()