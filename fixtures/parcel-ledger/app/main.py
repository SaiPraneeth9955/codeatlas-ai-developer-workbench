from fastapi import FastAPI, HTTPException

from app.rules import InvalidParcel, quote_parcel

app = FastAPI(title="Parcel Ledger")


@app.get("/quote")
def get_quote(weight_grams: int, destination: str) -> dict[str, int]:
    """Return a shipping quote for a supported destination."""
    try:
        return {"price_cents": quote_parcel(weight_grams, destination)}
    except InvalidParcel as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
