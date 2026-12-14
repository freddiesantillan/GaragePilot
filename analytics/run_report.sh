#!/bin/bash
set -e

REPORT="${1:?Provide a SQL report path}"

sudo docker exec -i garagepilot python -c "
import sqlite3
import sys

db = sqlite3.connect(
    'file:/app/data/garage.db?mode=ro',
    uri=True
)

cursor = db.execute(sys.stdin.read())
rows = cursor.fetchall()
headers = [column[0] for column in cursor.description]

print()
print(' | '.join(headers))
print('-' * 110)

for row in rows:
    print(' | '.join(
        str(value) if value is not None else 'N/A'
        for value in row
    ))

print()
print(f'Total rows: {len(rows)}')

db.close()
" < "$REPORT"
