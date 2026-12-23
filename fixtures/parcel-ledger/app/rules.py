from app.zones import base_rate


class InvalidParcel(ValueError):
    """The shipping tariff cannot price this parcel."""


def quote_parcel(weight_grams: int, destination: str) -> int:
    """Return a base tariff plus the charge for each billable kilogram."""
    if weight_grams <= 0:
        raise InvalidParcel("Weight must be positive")
    rate = base_rate(destination)
    if rate is None:
        raise InvalidParcel("Unsupported destination")
    billable_kg = weight_grams // 1000
    return rate + billable_kg * 125
