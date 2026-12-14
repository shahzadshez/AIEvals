from datetime import datetime, timedelta

from langchain.tools import tool

from .data import PURCHASES
from .schemas import PurchaseItem


@tool
def get_user_purchase_history(customer_id: str) -> dict:
    """Look up sample purchase history by customer ID."""
    return PURCHASES.get(customer_id, {"error": "User not found."})


@tool
def check_current_date_time(customer_id: str) -> dict:
    """Return the current date and time for a known sample customer."""
    if customer_id not in PURCHASES:
        return {"error": "User not found."}
    return {"current_date_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}


@tool
def calculate_right_refund(customer_id: str, items: list[PurchaseItem]) -> dict:
    """Calculate a refund for requested sample purchases within 30 days."""
    purchases = PURCHASES.get(customer_id)
    if purchases is None:
        return {"error": "User not found."}
    total = 0
    now = datetime.now()
    for item in items:
        purchase = purchases.get(item.name)
        if purchase is None:
            continue
        purchased_at = datetime.strptime(purchase["date"], "%Y-%m-%d")
        if purchased_at > now:
            return {"error": "Purchase date is in the future."}
        if now - purchased_at > timedelta(days=30):
            return {"error": "Refund period has expired."}
        total += purchase["price"]
    return {"refund_amount": total}


@tool
def issue_refund_ticket(customer_id: str, items: list[PurchaseItem]) -> dict:
    """Return a sample refund ticket confirmation without external side effects."""
    purchases = PURCHASES.get(customer_id)
    if purchases is None:
        return {"error": "User not found."}
    if not items:
        return {"error": "At least one item must be requested."}
    names = list(dict.fromkeys(item.name for item in items))
    missing = [name for name in names if name not in purchases]
    if missing:
        return {"error": f"Products not found: {', '.join(missing)}."}
    amount = sum(purchases[name]["price"] for name in names)
    return {"message": f"Refund ticket issued for {', '.join(names)} with amount ${amount}."}


REFUND_TOOLS = [get_user_purchase_history, check_current_date_time, calculate_right_refund, issue_refund_ticket]
