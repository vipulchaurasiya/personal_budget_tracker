# Personal Budget Tracker

DBTE7556 Introduction to Python Programming - CA4 Python Application Project

A small Python application for a student who wants to track a monthly allowance,
record spending and income by category, and see an early warning before the money runs out.
Amounts are in AED. Built with plain Python (logic) and Gradio (screen).

## Files
| File | Purpose |
|---|---|
| `budget_logic.py` | Validation functions, `BudgetTracker` and `StudentBudgetTracker` classes, JSON save/load |
| `test_budget.py` | Tests the logic before the screen is connected; writes `test_log.txt` |
| `app.py` | Gradio screen (buttons, table, summary) |
| `data/S101_2026-12.json` | Sample saved budget |
| `test_log.txt` | Expected vs actual results with PASS/FAIL |
| `screenshots/` | Labelled screen captures |

## Required packages
Python 3.9 or newer and Gradio:

    pip install -r requirements.txt

## Run the tests
    python test_budget.py

## Launch the app
    python app.py

Open the address shown in the terminal (normally http://127.0.0.1:7860).

## Use the app
1. Enter Student ID, Month (`YYYY-MM`) and Monthly allowance, then press **Start budget**.
2. Enter Description, Category, Type (Expense or Income) and Amount, then press **Add transaction**.
3. Press **Show summary** to see totals, balance, status and spending by category.
4. Press **Save budget**. The file is written to `data/<StudentID>_<Month>.json`.

## Open a saved record
Stop and restart the app, type the Budget ID (for example `S101_2026-12`) in
**Budget ID to load** and press **Load budget**. The same transactions and summary appear.

## Rules
- Funds = monthly allowance + extra income. Balance = funds - total expenses.
- Status: **On track**, **WARNING** at 80% of funds used or more, **OVER BUDGET** above 100%.
  (`StudentBudgetTracker` overrides the base class, which only reports over-budget.)
- Amounts must be numeric, finite and greater than zero; text fields must not be blank.
