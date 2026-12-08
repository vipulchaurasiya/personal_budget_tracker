"""
test_budget.py - tests the logic BEFORE the Gradio screen is connected.
Run:  python test_budget.py
Writes the results table to test_log.txt
"""

import shutil
import subprocess
import sys
import tempfile

from budget_logic import (BudgetTracker, StudentBudgetTracker, validate_amount,
                          validate_month, save_budget, load_budget)

results = []   # list of (id, test, expected, actual, passed)


def record(test_id, test, expected, actual):
    results.append((test_id, test, expected, actual, expected == actual))


def student(allowance=1000.0):
    return StudentBudgetTracker("S101", "2026-12", allowance)


# T1 - normal input ---------------------------------------------------------
t = student()
t.add_transaction("Groceries", "Food", "Expense", "200")
t.add_transaction("Metro card", "Transport", "Expense", "100")
record("T1", "Normal: allowance 1000, spend 200 + 100",
       "expenses 300.00 | balance 700.00 | On track",
       f"expenses {t.total_expenses():.2f} | balance {t.balance():.2f} | {t.status()}")

# T2 - just below the 80% boundary -----------------------------------------
t = student()
t.add_transaction("Shopping", "Shopping", "Expense", "799.99")
record("T2", "Boundary: spend 799.99 of 1000 (just below 80%)",
       "On track", t.status())

# T3 - exactly 80% ----------------------------------------------------------
t = student()
t.add_transaction("Shopping", "Shopping", "Expense", "800")
record("T3", "Boundary: spend exactly 800 of 1000 (80%)",
       "WARNING: 80.0% of your funds used", t.status())

# T4 - exactly 100% ---------------------------------------------------------
t = student()
t.add_transaction("Rent share", "Bills", "Expense", "1000")
record("T4", "Boundary: spend exactly 1000 of 1000 (100%)",
       "WARNING: 100.0% of your funds used | balance 0.00",
       f"{t.status()} | balance {t.balance():.2f}")

# T5 - over budget ----------------------------------------------------------
t = student()
t.add_transaction("Laptop bag", "Shopping", "Expense", "1000.01")
record("T5", "Boundary: spend 1000.01 of 1000",
       "OVER BUDGET by AED 0.01", t.status())

# T6 - income increases funds ----------------------------------------------
t = student()
t.add_transaction("Tutoring", "Other", "Income", "500")
t.add_transaction("Phone + internet", "Bills", "Expense", "1200")
record("T6", "Income 500 added, spend 1200 (funds 1500)",
       "funds 1500.00 | balance 300.00 | WARNING: 80.0% of your funds used",
       f"funds {t.funds():.2f} | balance {t.balance():.2f} | {t.status()}")

# T7 - inheritance: base class vs student class ----------------------------
base = BudgetTracker("S101", "2026-12", 1000.0)
base.add_transaction("Weekend", "Entertainment", "Expense", "900")
stud = student()
stud.add_transaction("Weekend", "Entertainment", "Expense", "900")
record("T7", "Override: spend 900 of 1000 in base vs student class",
       "base: On track | student: WARNING: 90.0% of your funds used",
       f"base: {base.status()} | student: {stud.status()}")

# T8 - category totals (dictionary) ----------------------------------------
t = student()
t.add_transaction("Lunch", "Food", "Expense", "30")
t.add_transaction("Dinner", "Food", "Expense", "45.50")
t.add_transaction("Taxi", "Transport", "Expense", "20")
t.add_transaction("Salary", "Other", "Income", "100")   # income is not counted
record("T8", "Category totals ignore income and add repeats",
       "{'Food': 75.5, 'Transport': 20.0}", str(t.category_totals()))

# T9 - INVALID ENTRY: 'fifty' -> try/except -> correct to '50' -> retry ------
t = student()
try:
    t.add_transaction("Gym", "Other", "Expense", "fifty")
    message = "no error"
except ValueError as err:
    message = str(err)
record("T9a", "Invalid price 'fifty' (ValueError caught)",
       "Enter a numeric amount. | transactions in list: 0",
       f"{message} | transactions in list: {len(t.transactions)}")
t.add_transaction("Gym", "Other", "Expense", "50")
record("T9b", "Corrected price '50' (retry)",
       "transactions in list: 1 | expenses 50.00",
       f"transactions in list: {len(t.transactions)} | expenses {t.total_expenses():.2f}")

# T10 - other invalid values -------------------------------------------------
for test_id, bad, expected in [
    ("T10a", "0", "Enter a valid amount greater than zero."),
    ("T10b", "-5", "Enter a valid amount greater than zero."),
    ("T10c", "nan", "Enter a valid amount greater than zero."),
    ("T10d", "inf", "Enter a valid amount greater than zero."),
    ("T10e", "", "Enter a numeric amount."),
]:
    try:
        validate_amount(bad)
        actual = "no error"
    except ValueError as err:
        actual = str(err)
    record(test_id, f"Invalid amount {bad!r}", expected, actual)

t = student()
try:
    t.add_transaction("   ", "Food", "Expense", "10")
    actual = "no error"
except ValueError as err:
    actual = str(err)
record("T10f", "Blank description", "Enter a description.", actual)

for test_id, bad, expected in [
    ("T10g", "December", "Enter the month as YYYY-MM, for example 2026-12."),
    ("T10h", "2026-13", "Enter the month as YYYY-MM, for example 2026-12."),
    ("T10i", "2026-12", "2026-12"),
]:
    try:
        actual = validate_month(bad)
    except ValueError as err:
        actual = str(err)
    record(test_id, f"Month input {bad!r}", expected, actual)

# T11 - save, RESTART (new Python process), load ----------------------------
folder = tempfile.mkdtemp()
t = student(1500.0)
t.add_transaction("Groceries", "Food", "Expense", "320")
t.add_transaction("Tutoring", "Other", "Income", "400")
budget_id = save_budget(t, folder)
code = (
    "from budget_logic import load_budget;"
    f"t = load_budget('{budget_id}', r'{folder}');"
    "print(len(t.transactions), f'{t.funds():.2f}', f'{t.balance():.2f}')"
)
out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True).stdout.strip()
record("T11", "Save, restart Python, load by ID",
       "2 1900.00 1580.00", out)
try:
    load_budget("NOPE_2026-01", folder)
    actual = "no error"
except ValueError as err:
    actual = str(err)
record("T12", "Load an ID that does not exist",
       "No saved budget found for ID NOPE_2026-01.", actual)
shutil.rmtree(folder)

# ---- print + save the log --------------------------------------------------
lines = [f"{'ID':<5}| {'Test':<52}| {'Expected':<60}| {'Actual':<60}| Result"]
lines.append("-" * len(lines[0]))
for test_id, test, expected, actual, passed in results:
    lines.append(f"{test_id:<5}| {test:<52}| {expected:<60}| {actual:<60}| "
                 f"{'PASS' if passed else 'FAIL'}")
total = len(results)
passed = sum(1 for r in results if r[4])
lines.append("")
lines.append(f"{passed} of {total} tests passed.")
log = "\n".join(lines)
print(log)
with open("test_log.txt", "w", encoding="utf-8") as f:
    f.write(log + "\n")
