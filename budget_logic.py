"""
budget_logic.py - Personal Budget Tracker (core logic, no Gradio here)

Test this file first (test_budget.py), then connect it to the Gradio screen (app.py).
Concepts used: functions, classes + inheritance, list, dict, tuple, loops,
try/except, JSON file handling.
"""

import json
import math
import os
from datetime import datetime

DATA_DIR = "data"

# Tuple: a fixed set of categories that never changes while the program runs.
CATEGORIES = ("Food", "Transport", "Entertainment", "Bills", "Shopping", "Other")
TYPES = ("Expense", "Income")


# --------------------------------------------------------------------------
# Validation functions (reusable)
# --------------------------------------------------------------------------
def validate_amount(value):
    """Convert value to a positive, finite float rounded to 2 decimals.

    Raises ValueError with a user-friendly message if the value is invalid.
    """
    try:
        amount = float(str(value).strip())      # fails for "fifty" -> ValueError
    except ValueError:
        raise ValueError("Enter a numeric amount.")
    if math.isnan(amount) or math.isinf(amount) or amount <= 0:
        raise ValueError("Enter a valid amount greater than zero.")
    return round(amount, 2)


def validate_text(value, message):
    """Trim spaces and require a non-blank string."""
    text = str(value).strip() if value is not None else ""
    if text == "":
        raise ValueError(message)
    return text


def validate_month(value):
    """Require a month written as YYYY-MM, for example 2026-12."""
    text = validate_text(value, "Enter the month as YYYY-MM, for example 2026-12.")
    try:
        datetime.strptime(text, "%Y-%m")
    except ValueError:
        raise ValueError("Enter the month as YYYY-MM, for example 2026-12.")
    return text


def make_budget_id(owner_id, month):
    """Build the ID used as the file name, e.g. S101_2026-12."""
    return f"{owner_id}_{month}".replace(" ", "")


# --------------------------------------------------------------------------
# Classes
# --------------------------------------------------------------------------
class BudgetTracker:
    """Tracks one person's budget for one month.

    funds    = monthly allowance + any extra income recorded
    balance  = funds - total expenses
    The base class only raises an alert when spending is over the funds.
    """

    WARNING_PERCENT = None      # base class: no early warning

    def __init__(self, owner_id, month, allowance):
        # Tuple keeps the two identifying details together.
        self.owner = (owner_id, month)
        self.allowance = allowance
        self.transactions = []   # list of dicts: one dict per transaction

    # ---- adding data ------------------------------------------------------
    def add_transaction(self, description, category, kind, amount):
        """Validate everything first, then append. Nothing is added on error."""
        description = validate_text(description, "Enter a description.")
        if category not in CATEGORIES:
            raise ValueError("Choose a category.")
        if kind not in TYPES:
            raise ValueError("Choose Expense or Income.")
        amount = validate_amount(amount)
        self.transactions.append({
            "description": description,
            "category": category,
            "type": kind,
            "amount": amount,
        })

    # ---- calculations (loops over the list) ------------------------------
    def total_income(self):
        total = 0.0
        for t in self.transactions:
            if t["type"] == "Income":
                total += t["amount"]
        return round(total, 2)

    def total_expenses(self):
        total = 0.0
        for t in self.transactions:
            if t["type"] == "Expense":
                total += t["amount"]
        return round(total, 2)

    def funds(self):
        return round(self.allowance + self.total_income(), 2)

    def balance(self):
        return round(self.funds() - self.total_expenses(), 2)

    def category_totals(self):
        """Dictionary: category -> total spent. Only expenses are counted."""
        totals = {}
        for t in self.transactions:
            if t["type"] == "Expense":
                totals[t["category"]] = round(
                    totals.get(t["category"], 0.0) + t["amount"], 2)
        return totals

    def percent_used(self):
        if self.funds() == 0:
            return 0.0
        return round(self.total_expenses() / self.funds() * 100, 1)

    def status(self):
        """Return an alert message. Subclasses can change the warning level."""
        if self.total_expenses() > self.funds():
            return f"OVER BUDGET by AED {abs(self.balance()):.2f}"
        if (self.WARNING_PERCENT is not None
                and self.total_expenses() * 100 >= self.funds() * self.WARNING_PERCENT):
            return f"WARNING: {self.percent_used():.1f}% of your funds used"
        return "On track"

    # ---- output -----------------------------------------------------------
    def display_summary(self):
        """Markdown summary with every amount in AED to 2 decimals."""
        lines = [
            f"### Budget summary - {self.owner[0]} ({self.owner[1]})",
            "",
            f"| Item | Amount (AED) |",
            f"|---|---:|",
            f"| Monthly allowance | {self.allowance:.2f} |",
            f"| Extra income | {self.total_income():.2f} |",
            f"| **Total funds** | **{self.funds():.2f}** |",
            f"| Total expenses | {self.total_expenses():.2f} |",
            f"| **Balance left** | **{self.balance():.2f}** |",
            f"| Funds used | {self.percent_used():.1f}% |",
            "",
            f"**Status: {self.status()}**",
        ]
        totals = self.category_totals()
        if totals:
            lines += ["", "**Spending by category**", "",
                      "| Category | Spent (AED) |", "|---|---:|"]
            for cat, amt in totals.items():
                lines.append(f"| {cat} | {amt:.2f} |")
        return "\n".join(lines)

    def table_rows(self):
        """Rows for the Gradio table."""
        return [[t["description"], t["category"], t["type"], f"{t['amount']:.2f}"]
                for t in self.transactions]

    # ---- saving / loading -------------------------------------------------
    def to_dict(self):
        return {
            "owner_id": self.owner[0],
            "month": self.owner[1],
            "allowance": self.allowance,
            "mode": self.__class__.__name__,
            "transactions": self.transactions,
            "totals": {
                "funds": self.funds(),
                "expenses": self.total_expenses(),
                "balance": self.balance(),
                "status": self.status(),
            },
        }


class StudentBudgetTracker(BudgetTracker):
    """Student version: inherits everything and overrides the alert rule.

    Gives an early warning once 80% of the funds are spent.
    """

    WARNING_PERCENT = 80


# --------------------------------------------------------------------------
# File handling (JSON)
# --------------------------------------------------------------------------
def save_budget(tracker, folder=DATA_DIR):
    """Write the budget to data/<owner>_<month>.json and return the budget ID."""
    os.makedirs(folder, exist_ok=True)
    budget_id = make_budget_id(*tracker.owner)
    path = os.path.join(folder, f"{budget_id}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(tracker.to_dict(), f, indent=2)
    return budget_id


def load_budget(budget_id, folder=DATA_DIR):
    """Read a saved budget and rebuild a StudentBudgetTracker object."""
    budget_id = validate_text(budget_id, "Enter a budget ID.").replace(" ", "")
    path = os.path.join(folder, f"{budget_id}.json")
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        raise ValueError(f"No saved budget found for ID {budget_id}.")
    tracker = StudentBudgetTracker(data["owner_id"], data["month"], data["allowance"])
    tracker.transactions = data["transactions"]
    return tracker
