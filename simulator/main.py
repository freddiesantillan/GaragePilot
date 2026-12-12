from datetime import datetime

def log(message):
    print(datetime.now().strftime("%H:%M:%S"), message)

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