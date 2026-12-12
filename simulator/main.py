from datetime import datetime
from pathlib import Path
from database import initialize_database, save_event
from logic import should_open_garage

LOG_FILE = Path(__file__).with_name("activity.log")

initialize_database()

def log(message):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    entry = f"[{timestamp}] {message}"

    print(entry)

    with LOG_FILE.open("a", encoding="utf-8") as file:
        file.write(entry + "\n")

    save_event(timestamp, message)
garage_open = False
away = True

while True:
    print("Door open:", garage_open, "| Away:", away)
    command = input("arrive / guest / leave / open / close / quit > ").strip().lower()

    if command == "quit":
        break

    elif command == "guest":
        log("Access denied.")

    elif command == "leave":
        away = True
        log("Departure recorded.")

    elif command == "arrive":
        if should_open_garage(True, away, garage_open):
            garage_open = True
            log("Welcome home. Garage opened.")
        elif not away:
            log("Duplicate arrival ignored.")
        else:
            log("Already open.")

        away = False

    elif command in ("open", "close"):
        garage_open = command == "open"
        log("Manual " + command)

    else:
        log("Unknown command.")