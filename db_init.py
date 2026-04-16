# ============================================================
# db_init.py — MongoDB Seed Script for Budget Analyzer
# Run once to insert sample transactions into BudgetDB
# Usage: python db_init.py
# ============================================================

from pymongo import MongoClient
from datetime import datetime

MONGO_URI = "mongodb://localhost:27017"
DB_NAME   = "BudgetDB"

client = MongoClient(MONGO_URI)
db     = client[DB_NAME]
transactions_col = db["transactions"]

# Clear existing data (optional — comment out to keep existing records)
transactions_col.delete_many({})
print("Cleared existing transactions.")

# ── Sample seed documents ──
sample_transactions = [
    {
        "amount":     450.00,
        "date":       "2026-04-14",
        "merchant":   "Swiggy",
        "category":   "food",
        "type":       "expense",
        "created_at": datetime.utcnow().isoformat()
    },
    {
        "amount":     1200.00,
        "date":       "2026-04-13",
        "merchant":   "Amazon",
        "category":   "shopping",
        "type":       "expense",
        "created_at": datetime.utcnow().isoformat()
    },
    {
        "amount":     350.00,
        "date":       "2026-04-12",
        "merchant":   "Uber",
        "category":   "transport",
        "type":       "expense",
        "created_at": datetime.utcnow().isoformat()
    },
    {
        "amount":     800.00,
        "date":       "2026-04-11",
        "merchant":   "Airtel",
        "category":   "bills",
        "type":       "expense",
        "created_at": datetime.utcnow().isoformat()
    },
    {
        "amount":     600.00,
        "date":       "2026-04-10",
        "merchant":   "Zomato",
        "category":   "food",
        "type":       "expense",
        "created_at": datetime.utcnow().isoformat()
    },
]

result = transactions_col.insert_many(sample_transactions)
print(f"Inserted {len(result.inserted_ids)} sample transactions into BudgetDB.transactions")
print("IDs:", [str(i) for i in result.inserted_ids])
print("\nDone! You can now run: python app.py")
