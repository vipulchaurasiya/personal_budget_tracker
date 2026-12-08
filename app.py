"""
app.py - Gradio screen for the Personal Budget Tracker.
Run:  python app.py      then open http://127.0.0.1:7860
The current StudentBudgetTracker is kept in gr.State so every button uses
the same list of transactions.
"""

import gradio as gr

from budget_logic import (CATEGORIES, TYPES, StudentBudgetTracker, load_budget,
                          make_budget_id, save_budget, validate_amount,
                          validate_month, validate_text)

TABLE_HEADERS = ["Description", "Category", "Type", "Amount (AED)"]
NO_CHANGE = gr.update()


def start_budget(owner_id, month, allowance, current):
    """Validate the details and open an empty budget. Keep the old one on error."""
    try:
        owner_id = validate_text(owner_id, "Enter the student ID.")
        month = validate_month(month)
        allowance = validate_amount(allowance)
    except ValueError as err:
        return current, NO_CHANGE, f"Error: {err}", NO_CHANGE
    tracker = StudentBudgetTracker(owner_id, month, allowance)
    return (tracker, [], f"Budget opened. Budget ID: {make_budget_id(owner_id, month)}",
            "*Add transactions, then press Show summary.*")


def add_transaction(description, category, kind, amount, current):
    """Check a budget is open, then call add_transaction(). Cart stays intact on error."""
    if current is None:
        return current, NO_CHANGE, "Error: Start a budget first.", NO_CHANGE, NO_CHANGE, NO_CHANGE
    try:
        current.add_transaction(description, category, kind, amount)
    except ValueError as err:
        return (current, current.table_rows(), f"Error: {err}",
                NO_CHANGE, NO_CHANGE, NO_CHANGE)
    return (current, current.table_rows(), "Transaction added.",
            "*Press Show summary to update the totals.*", "", "")


def show_summary(current):
    if current is None:
        return "Error: Start a budget first.", "*No budget open.*"
    if not current.transactions:
        return "Error: Add at least one transaction.", "*No transactions yet.*"
    return "Summary ready.", current.display_summary()


def save_current(current):
    if current is None:
        return "Error: Start a budget first."
    if not current.transactions:
        return "Error: Add at least one transaction before saving."
    budget_id = save_budget(current)
    return f"Saved. Budget ID: {budget_id}"


def load_saved(budget_id):
    try:
        tracker = load_budget(budget_id)
    except ValueError as err:
        return (NO_CHANGE, NO_CHANGE, NO_CHANGE, NO_CHANGE, NO_CHANGE,
                f"Error: {err}", NO_CHANGE)
    return (tracker, tracker.owner[0], tracker.owner[1], tracker.allowance,
            tracker.table_rows(), f"Loaded budget {make_budget_id(*tracker.owner)}.",
            tracker.display_summary())


with gr.Blocks(title="Personal Budget Tracker") as demo:
    gr.Markdown("# Personal Budget Tracker\nTrack a student's monthly allowance, "
                "spending and savings in AED.")
    order = gr.State(None)

    with gr.Row():
        with gr.Column():
            gr.Markdown("### 1. Start a budget")
            owner_box = gr.Textbox(label="Student ID", placeholder="e.g. S101")
            month_box = gr.Textbox(label="Month (YYYY-MM)", placeholder="e.g. 2026-12")
            allowance_box = gr.Textbox(label="Monthly allowance (AED)", placeholder="e.g. 1500")
            start_btn = gr.Button("Start budget", variant="primary")

            gr.Markdown("### 2. Add a transaction")
            desc_box = gr.Textbox(label="Description", placeholder="e.g. Groceries")
            cat_box = gr.Dropdown(CATEGORIES, value=CATEGORIES[0], label="Category")
            type_box = gr.Radio(TYPES, value=TYPES[0], label="Type")
            amount_box = gr.Textbox(label="Amount (AED)", placeholder="e.g. 45.50")
            add_btn = gr.Button("Add transaction", variant="primary")

            gr.Markdown("### 3. Summary, save and load")
            summary_btn = gr.Button("Show summary")
            save_btn = gr.Button("Save budget")
            load_id_box = gr.Textbox(label="Budget ID to load", placeholder="e.g. S101_2026-12")
            load_btn = gr.Button("Load budget")

        with gr.Column():
            status_box = gr.Textbox(label="Status message", interactive=False)
            table = gr.Dataframe(headers=TABLE_HEADERS, value=[], interactive=False,
                                 label="Transactions")
            summary_md = gr.Markdown("*No budget open.*")

    start_btn.click(start_budget, [owner_box, month_box, allowance_box, order],
                    [order, table, status_box, summary_md])
    add_btn.click(add_transaction, [desc_box, cat_box, type_box, amount_box, order],
                  [order, table, status_box, summary_md, desc_box, amount_box])
    summary_btn.click(show_summary, [order], [status_box, summary_md])
    save_btn.click(save_current, [order], [status_box])
    load_btn.click(load_saved, [load_id_box],
                   [order, owner_box, month_box, allowance_box, table, status_box, summary_md])

if __name__ == "__main__":
    demo.launch()
