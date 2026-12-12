def should_open_garage(authorized, away, garage_open):
    return authorized and away and not garage_open