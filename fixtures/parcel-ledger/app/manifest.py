import sqlite3


def create_manifest(connection: sqlite3.Connection, destination: str, weight_grams: int) -> int:
    """Record a parcel and return its generated manifest ID."""
    cursor = connection.execute(
        "INSERT INTO parcels(destination, weight_grams) VALUES (?, ?)",
        (destination, weight_grams),
    )
    return int(cursor.lastrowid or 0)
