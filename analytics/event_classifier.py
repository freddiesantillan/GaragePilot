def classify_event(action, previous_state, new_state):

    previous = "open" if previous_state else "closed"
    current = "open" if new_state else "closed"

    if action == "arrive":
        source = "simulated_arrival"

        if previous != current:
            event_type = "open"
            status = "success"
        else:
            event_type = "arrival"
            status = "ignored"

    elif action == "leave":
        event_type = "departure"
        source = "simulated_departure"
        status = "success"

    elif action == "guest":
        event_type = "access_attempt"
        source = "guest"
        status = "denied"

    elif action in ("open", "close"):
        event_type = action
        source = "manual"
        status = (
            "success" if previous != current
            else "ignored"
        )

    else:
        raise ValueError(f"Unknown action: {action}")

    return (
        event_type,
        source,
        status,
        previous,
        current
    )
