from datetime import datetime
from pathlib import Path

LOG_FILE = Path(__file__).with_name("activity.log")

def log(message):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    entry = f"[{timestamp}] {message}"

    print(entry)

    with LOG_FILE.open("a", encoding="utf-8") as file:
        file.write(entry + "\n")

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
        if not away:
            log("Duplicate arrival ignored.")
        elif garage_open:
            log("Already open.")
        else:
            garage_open = True
            log("Welcome home. Garage opened.")

        away = False

    elif command in ("open", "close"):
        garage_open = command == "open"
        log("Manual " + command)

    else:
        log("Unknown command.")