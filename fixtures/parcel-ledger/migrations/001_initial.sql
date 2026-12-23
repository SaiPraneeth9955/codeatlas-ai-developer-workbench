CREATE TABLE parcels (
    id INTEGER PRIMARY KEY,
    destination TEXT NOT NULL,
    weight_grams INTEGER NOT NULL CHECK (weight_grams > 0)
);
