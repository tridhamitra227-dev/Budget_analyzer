# ============================================================
# Budget Analyzer Engine - Flask Backend
# Modules: Data Ingestion → Regex → Cleaning → MongoDB → Analyzer
# Database: MongoDB  |  Collection: transactions (BudgetDB)
# ============================================================

from flask import Flask, render_template, request, jsonify
import re
from datetime import datetime, date
from pymongo import MongoClient
from bson import ObjectId

app = Flask(__name__)

# ─────────────────────────────────────────────
# DATABASE CONFIG — MongoDB
# ─────────────────────────────────────────────
MONGO_URI = "mongodb://localhost:27017"
DB_NAME   = "BudgetDB"

client = MongoClient(MONGO_URI)
db     = client[DB_NAME]
transactions_col = db["transactions"]

MONTHLY_BUDGET = 10000   # Set your monthly budget limit here (₹)
INCOME         = 15000   # Set your monthly income here (₹)


# ─────────────────────────────────────────────
# MODULE 1: DATA INGESTION
# Read & Capture Incoming Data
# ─────────────────────────────────────────────
def ingest_message(raw_text):
    """Accepts raw SMS/email/log text and passes it to Regex Engine."""
    return raw_text.strip()


# ─────────────────────────────────────────────
# MODULE 2: REGEX PROCESSING ENGINE
# Extract Amount, Date, Merchant
# ─────────────────────────────────────────────
def regex_extract(text):
    """
    Extracts: amount, date, merchant from unstructured message text.
    Returns a dict with extracted fields (None if not found).
    """
    # Amount: match ₹ or Rs or INR followed by digits
    amount_match = re.search(
        r'(?:Rs\.?|INR|₹)\s*([\d,]+(?:\.\d{1,2})?)',
        text, re.IGNORECASE
    )
    # Date: match common formats DD/MM/YYYY, DD-MM-YYYY, YYYY-MM-DD
    date_match = re.search(
        r'(\d{2}[\/\-]\d{2}[\/\-]\d{4}|\d{4}[\/\-]\d{2}[\/\-]\d{2})',
        text
    )
    # Merchant: text after "at" or "to" keyword
    merchant_match = re.search(
        r'(?:at|to|from|@)\s+([A-Za-z0-9 &\'.\-]+?)(?:\s+on|\s+for|\s+via|\s*$)',
        text, re.IGNORECASE
    )

    amount   = amount_match.group(1).replace(',', '') if amount_match else None
    raw_date = date_match.group(1) if date_match else None
    merchant = merchant_match.group(1).strip() if merchant_match else "Unknown"

    return {
        "amount":   amount,
        "raw_date": raw_date,
        "merchant": merchant
    }


# ─────────────────────────────────────────────
# MODULE 3: DATA CLEANING & TRANSFORMATION
# Format, Validate, Categorize
# ─────────────────────────────────────────────
CATEGORIES = {
    "food":      ["swiggy", "zomato", "mcdonald", "kfc", "pizza", "restaurant",
                  "cafe", "grocery", "bigbasket", "blinkit", "dmart", "supermarket"],
    "transport": ["uber", "ola", "rapido", "petrol", "fuel", "metro", "irctc",
                  "train", "bus", "flight", "indigo", "airline"],
    "bills":     ["electricity", "water", "gas", "wifi", "airtel", "jio", "bsnl",
                  "broadband", "recharge", "utility", "insurance"],
    "shopping":  ["amazon", "flipkart", "myntra", "ajio", "meesho", "snapdeal",
                  "nykaa", "mall", "store", "retail"]
}

def clean_and_transform(extracted):
    """Format date, validate amount, assign category."""
    errors = []

    # --- Validate Amount ---
    try:
        amount = float(extracted["amount"]) if extracted["amount"] else None
        if amount is None or amount <= 0:
            errors.append("Invalid or missing amount.")
            amount = None
    except ValueError:
        errors.append("Amount is not numeric.")
        amount = None

    # --- Format Date ---
    txn_date = None
    if extracted["raw_date"]:
        for fmt in ("%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d", "%Y/%m/%d"):
            try:
                txn_date = datetime.strptime(extracted["raw_date"], fmt).date()
                break
            except ValueError:
                continue
    if txn_date is None:
        txn_date = date.today()   # default to today

    # --- Categorize ---
    merchant_lower = extracted["merchant"].lower()
    category = "shopping"   # default
    for cat, keywords in CATEGORIES.items():
        if any(kw in merchant_lower for kw in keywords):
            category = cat
            break

    return {
        "amount":   amount,
        "date":     txn_date.isoformat(),
        "merchant": extracted["merchant"],
        "category": category,
        "errors":   errors
    }


# ─────────────────────────────────────────────
# MODULE 4: DATABASE STORAGE (MongoDB)
# Store Documents in BudgetDB.transactions
# ─────────────────────────────────────────────
def save_transaction(data):
    """Inserts a clean transaction document into MongoDB."""
    document = {
        "amount":   data["amount"],
        "date":     data["date"],
        "merchant": data["merchant"],
        "category": data["category"],
        "type":     "expense",
        "created_at": datetime.utcnow().isoformat()
    }
    result = transactions_col.insert_one(document)
    return str(result.inserted_id)


def get_all_transactions():
    """Fetches all transactions from MongoDB, most recent first."""
    cursor = transactions_col.find().sort("created_at", -1)
    rows = []
    for doc in cursor:
        rows.append({
            "id":       str(doc["_id"]),
            "amount":   doc.get("amount", 0),
            "date":     doc.get("date", ""),
            "merchant": doc.get("merchant", ""),
            "category": doc.get("category", "shopping"),
            "type":     doc.get("type", "expense")
        })
    return rows


def get_total_spent():
    """Aggregation pipeline: sum of all expense amounts."""
    pipeline = [
        { "$match": { "type": "expense" } },
        { "$group": { "_id": None, "total": { "$sum": "$amount" } } }
    ]
    result = list(transactions_col.aggregate(pipeline))
    return result[0]["total"] if result else 0.0


def get_category_totals():
    """Aggregation pipeline: group spending by category."""
    pipeline = [
        { "$group": { "_id": "$category", "total": { "$sum": "$amount" } } }
    ]
    result = list(transactions_col.aggregate(pipeline))
    totals = {"food": 0.0, "transport": 0.0, "bills": 0.0, "shopping": 0.0}
    for doc in result:
        cat = doc["_id"]
        if cat in totals:
            totals[cat] = doc["total"]
    return totals


# ─────────────────────────────────────────────
# MODULE 5: BUDGET ANALYZER ENGINE
# Multi-Level Budget Check
# ─────────────────────────────────────────────

PRIORITY_MAP = {
    "food":      "High",    # Needs
    "bills":     "High",    # Needs
    "transport": "Medium",  # Optional
    "shopping":  "Low"      # Wants
}

def analyze_budget(transactions):
    """
    Multi-level budget check:
    1. Overall budget check
    2. Category-wise spending    (MongoDB aggregation)
    3. Daily essentials pool check
    4. Priority fulfillment
    5. Status decision (GREEN / YELLOW / RED)
    """
    # Use aggregation results for accuracy
    cat_totals  = get_category_totals()
    total_spent = sum(cat_totals.values())

    # 1. Overall Budget Check
    remaining = INCOME - total_spent

    # 2. Category-wise Percentages
    cat_percent = {}
    for cat, spent in cat_totals.items():
        cat_percent[cat] = round((spent / MONTHLY_BUDGET) * 100, 1) if MONTHLY_BUDGET > 0 else 0

    # 3. Daily Expenses Priority Pool (Food + Groceries)
    daily_essentials = cat_totals["food"]
    daily_pool_safe  = daily_essentials < (MONTHLY_BUDGET * 0.30)

    # 4. Priority Fulfillment
    priority_totals = {"High": 0.0, "Medium": 0.0, "Low": 0.0}
    for t in transactions:
        p = PRIORITY_MAP.get(t.get("category", "shopping"), "Low")
        priority_totals[p] += float(t["amount"] or 0)

    # 5. Status Decision
    pct_used = (total_spent / MONTHLY_BUDGET * 100) if MONTHLY_BUDGET > 0 else 0
    if pct_used <= 70:
        status     = "GREEN"
        status_msg = "Safe — You are within your budget."
    elif pct_used <= 90:
        status     = "YELLOW"
        status_msg = "Near Limit — Be cautious with spending."
    else:
        status     = "RED"
        status_msg = "Budget Exceeded — You have overspent!"

    return {
        "total_spent":      round(total_spent, 2),
        "total_income":     INCOME,
        "remaining":        round(remaining, 2),
        "monthly_budget":   MONTHLY_BUDGET,
        "pct_used":         round(pct_used, 1),
        "cat_totals":       {k: round(v, 2) for k, v in cat_totals.items()},
        "cat_percent":      cat_percent,
        "daily_essentials": round(daily_essentials, 2),
        "daily_pool_safe":  daily_pool_safe,
        "priority_totals":  {k: round(v, 2) for k, v in priority_totals.items()},
        "status":           status,
        "status_msg":       status_msg
    }


# ─────────────────────────────────────────────
# MODULE 6: AI RECOMMENDATION SYSTEM
# Simple Rule-Based Spending Tips
# ─────────────────────────────────────────────
def get_recommendations(analysis):
    """Rule-based recommendations based on budget status and category spending."""
    tips   = []
    status = analysis["status"]
    cat    = analysis["cat_percent"]

    if status == "RED":
        tips.append("You have exceeded your budget! Consider pausing non-essential purchases immediately.")
        if cat.get("shopping", 0) > 30:
            tips.append("Shopping is consuming over 30% of your budget. Try to reduce online shopping.")
        if cat.get("transport", 0) > 20:
            tips.append("Transport costs are high. Consider using public transport or carpooling.")
    elif status == "YELLOW":
        tips.append("You are nearing your budget limit. Avoid impulse purchases for the rest of the month.")
        if cat.get("food", 0) > 35:
            tips.append("Food spending is above 35%. Try cooking at home more often to save money.")
    else:
        tips.append("Great job! You are managing your budget well. Keep it up!")
        if analysis["remaining"] > (analysis["monthly_budget"] * 0.30):
            tips.append("You have a healthy remaining balance. Consider putting some into savings.")

    if not analysis["daily_pool_safe"]:
        tips.append("Daily essential (Food/Groceries) spending seems high. Review your grocery bills.")

    if analysis["priority_totals"].get("Low", 0) > analysis["priority_totals"].get("High", 0):
        tips.append("You are spending more on Wants than Needs. Reprioritize your expenses.")

    return tips


# ─────────────────────────────────────────────
# FLASK ROUTES
# ─────────────────────────────────────────────
@app.route("/")
def index():
    transactions = get_all_transactions()
    analysis     = analyze_budget(transactions)
    tips         = get_recommendations(analysis)
    return render_template("index.html",
                           transactions=transactions,
                           analysis=analysis,
                           tips=tips)

@app.route("/process", methods=["POST"])
def process():
    raw_text = request.form.get("message", "").strip()
    result   = {"input": raw_text}

    if not raw_text:
        result["error"] = "Please enter a message."
        return jsonify(result)

    # Pipeline: Ingest → Regex → Clean → MongoDB → Analyze
    ingested  = ingest_message(raw_text)
    extracted = regex_extract(ingested)
    cleaned   = clean_and_transform(extracted)

    result["extracted"] = {
        "amount":   extracted["amount"],
        "date":     extracted["raw_date"],
        "merchant": extracted["merchant"]
    }
    result["cleaned"] = cleaned

    if cleaned["errors"]:
        result["error"] = "; ".join(cleaned["errors"])
        return jsonify(result)

    txn_id       = save_transaction(cleaned)
    transactions = get_all_transactions()
    analysis     = analyze_budget(transactions)
    tips         = get_recommendations(analysis)

    result["txn_id"]   = txn_id
    result["analysis"] = analysis
    result["tips"]     = tips
    result["success"]  = True
    return jsonify(result)


if __name__ == "__main__":
    app.run(debug=True, port=5000)
