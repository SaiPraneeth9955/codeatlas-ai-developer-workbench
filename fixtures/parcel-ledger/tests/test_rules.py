import pytest
from app.rules import InvalidParcel, quote_parcel


def test_exact_kilogram():
    assert quote_parcel(1000, "local") == 625


def test_rejects_unknown_destination():
    with pytest.raises(InvalidParcel, match="Unsupported destination"):
        quote_parcel(1000, "unknown")
