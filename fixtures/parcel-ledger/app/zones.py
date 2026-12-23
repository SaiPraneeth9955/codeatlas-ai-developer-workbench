RATES = {"local": 500, "regional": 850, "remote": 1200}


def base_rate(destination: str) -> int | None:
    """Look up a destination tariff in cents."""
    return RATES.get(destination.strip().lower())
