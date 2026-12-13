from langchain.tools import tool
from data import users_data
from dotenv import load_dotenv
import logging
from objects import Answer, PurchaseItems
from datetime import datetime, timedelta

load_dotenv()

logging.basicConfig(
    level=logging.INFO, 
    format='%(asctime)s - %(levelname)s - %(message)s',
    filename='agents.log',
    filemode='a')

@tool
def get_user_purchase_history(customer_id: str) -> dict:
    """
    This tool allows you to get the purchase history of a user by providing their customer ID or email address.
    """
    logging.info(f"Agent is fetching purchase history for customer ID: {customer_id}")
    if customer_id in users_data:
        return users_data[customer_id]
    else:
        return {"error": "User not found."}

@tool
def calculate_right_refund(customer_id: str, items: list[PurchaseItems]) -> dict:
    """
    This tool allows you to get the refund amount for a specific product in a list 
    by providing the customer ID and the list of items with their purchase date. Once got , 
    it will return the refund amount or an error message if the refund cannot be processed.   
    """
    logging.info(f"Agent is checking refund for customer ID: {customer_id} and item(s): {items}")
    if customer_id in users_data:
        print(f'customer is present in the data: {customer_id}')
        total_refund_amount = 0
        for requested_items in items:
            print(f'checking for item: {requested_items.name}')
            if requested_items.name not in users_data[customer_id]:
                continue
            item_purchase_date = datetime.strptime(users_data[customer_id][requested_items.name]["date"], "%Y-%m-%d")
            item_price = users_data[customer_id][requested_items.name]["price"]
            current_date = datetime.now()
            if item_purchase_date > current_date:
                return {"error": "Purchase date is in the future."}
            elif current_date - item_purchase_date > timedelta(days=30):
                return {"error": "Refund period has expired."}
            else:
                total_refund_amount += item_price
        
        return {"refund_amount": total_refund_amount,
}
    return {"error": "User not found."}
        

@tool
def issue_refund_ticket(customer_id: str, items: list[PurchaseItems]) -> dict:
    """
    Issue a refund ticket for the requested item names belonging to a customer.
    Look up each exact item name and its price in the customer's purchase data.
    Return an error if any requested item is missing.
    """
    logging.info(f"Agent is issuing refund ticket for customer ID: {customer_id}, item(s): {items}")
    user_items = users_data.get(customer_id)
    if user_items is None:
        return {"error": "User not found."}
    if not items:
        return {"error": "At least one item must be requested."}

    requested_names = list(dict.fromkeys(item.name for item in items))
    missing_names = [name for name in requested_names if name not in user_items]
    if missing_names:
        return {"error": f"Products not found: {', '.join(missing_names)}."}

    refund_amount = sum(user_items[name]["price"] for name in requested_names)
    return {
        "message": f"Refund ticket issued for {', '.join(requested_names)} with amount ${refund_amount}."
    }

@tool
def check_current_date_time(customer_id: str) -> str:
    """
    This tool allows you to check the current date and time.
    """
    logging.info(f"Agent is checking current date and time for customer ID: {customer_id}")
    if customer_id not in users_data:
        return {"error": "User not found."}
    current_date_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    logging.info(f"Agent is checking current date and time: {current_date_time}")
    return {"current_date_time": current_date_time}

if __name__ == "__main__":
    # print(get_user_purchase_history.invoke({"customer_id": "user123"}))
    # print(check_current_date_time.invoke({"customer_id": "user123"}))
    # print(calculate_right_refund.invoke({"customer_id": "user123", "items": [{"name": "book"},{"name": "penn"},{"name": "slate"}]}))
    print(issue_refund_ticket.invoke({"customer_id": "user123", "items": [{"name": "pen"}, {"name": "book"}]}))
    
