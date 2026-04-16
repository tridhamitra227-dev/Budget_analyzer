# Budget Analyzer Engine
### बजट विश्लेषक इंजन

A Python Flask + MongoDB system that parses SMS/email/log messages to track and analyze your budget.  
Strictly implements the architecture diagram: **Input → Regex → Cleaning → MongoDB → Analysis → Dashboard**.

---

## Project Structure

```
/project
  ├── app.py               ← Flask backend (all 6 modules, PyMongo)
  ├── db_init.py           ← MongoDB seed script (run once for sample data)
  ├── templates/
  │     └── index.html     ← Dashboard UI + input form
  ├── static/
  │     └── style.css      ← Styling
  └── README.md            ← This file
```

---

## Prerequisites

- Python 3.8+
- MongoDB Community Server running locally on port **27017**
- pip

---

## Setup Instructions

### Step 1 — Install Python dependencies

```bash
pip install flask pymongo
```

### Step 2 — Start MongoDB

Make sure MongoDB is running locally:

```bash
# Windows (if installed as a service, it may already be running)
net start MongoDB

# Or start mongod manually:
mongod --dbpath "C:\data\db"
```

> **No manual schema creation needed.** MongoDB creates the `BudgetDB` database and `transactions` collection automatically on first insert.

### Step 3 — (Optional) Load sample data

Run the seed script once to pre-populate sample transactions:

```bash
python db_init.py
```

You should see:
```
Cleared existing transactions.
Inserted 5 sample transactions into BudgetDB.transactions
Done! You can now run: python app.py
```

### Step 4 — Run the application

```bash
python app.py
```

### Step 5 — Open in browser

```
http://localhost:5000
```

---

## MongoDB Database Design

**Database:** `BudgetDB`  
**Collection:** `transactions`

Document schema (no rigid schema — MongoDB is schemaless):

```json
{
  "_id":        "ObjectId (auto-generated)",
  "amount":     450.00,
  "date":       "2026-04-14",
  "merchant":   "Swiggy",
  "category":   "food",
  "type":       "expense",
  "created_at": "2026-04-14T11:00:00"
}
```

---

## MongoDB Operations Used

| Operation              | MongoDB Query                                      |
|------------------------|----------------------------------------------------|
| Insert transaction     | `transactions.insert_one({...})`                   |
| Fetch all transactions | `transactions.find().sort("created_at", -1)`       |
| Total spent            | `aggregate([{$match:{type:"expense"}}, {$group:{_id:null, total:{$sum:"$amount"}}}])` |
| Category-wise totals   | `aggregate([{$group:{_id:"$category", total:{$sum:"$amount"}}}])` |

---

## How to Use

1. Paste a bank SMS, email alert, or log message into the text box.
2. Click **Analyze →**
3. The system will:
   - Extract Amount, Date, Merchant using Regex
   - Clean, validate, and categorize the transaction
   - Save it to **MongoDB** (`BudgetDB.transactions`)
   - Run the Budget Analyzer Engine
   - Display GREEN / YELLOW / RED status
   - Show AI-generated spending tips

---

## Example Input Messages

```
Debit of Rs. 450 at Swiggy on 14/04/2026 via UPI
Your a/c debited INR 1200 at Amazon on 13/04/2026
Rs.350 paid to Uber on 12-04-2026
Transaction of Rs 800 at Airtel on 11/04/2026
```

---

## Module-to-Code Mapping

| Diagram Block              | Code Location                              |
|---------------------------|--------------------------------------------|
| SMS / Email / Logs         | `<textarea>` in index.html                |
| Data Ingestion Module      | `ingest_message()` in app.py              |
| Regex Processing Engine    | `regex_extract()` in app.py               |
| Data Cleaning & Transform  | `clean_and_transform()` in app.py         |
| Database Storage (MongoDB) | `save_transaction()` + `db_init.py`       |
| Budget Analyzer Engine     | `analyze_budget()` in app.py              |
| AI Recommendation System   | `get_recommendations()` in app.py         |
| User Dashboard / Alerts UI | `index.html` + `style.css`                |

---

## Status Logic

| Status | Condition              | Color         |
|--------|------------------------|---------------|
| GREEN  | Budget used ≤ 70%      | 🟢 Safe        |
| YELLOW | Budget used 71–90%     | 🟡 Near Limit  |
| RED    | Budget used > 90%      | 🔴 Exceeded    |

---

*Academic Project — Budget Analyzer Engine | Flask + PyMongo + MongoDB*
