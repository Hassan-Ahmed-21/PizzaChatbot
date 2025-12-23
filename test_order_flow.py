import json
import re

# Mocking the logic from app.py for testing purposes
def load_knowledge_base():
    with open('knowledgebased.json', 'r') as f:
        return json.load(f)

kb = load_knowledge_base()

def flatten_menu(menu):
    items = {}
    for category, item_list in menu.items():
        for item in item_list:
            items[item['name'].lower()] = item
    return items

menu_items = flatten_menu(kb['menu'])

# Mocking get_policy_response
def get_policy_response(query):
    query = query.lower()
    if "return" in query:
        return kb['policies']['returns']
    elif "refund" in query:
        return kb['policies']['refunds']
    elif "shipping" in query: 
        return kb['policies']['shipping']
    
    # Store Info / Capacity Check
    if "hall" in query or "capacity" in query or "seats" in query or "sitting" in query or "big" in query:
        if "hall" in query or "store" in query or "place" in query or "capacity" in query or "seats" in query:
             return kb['store_info'].get('seating_capacity', "We have a comfortable dining area.")
    
    # Booking Check
    if "booking" in query or "reservation" in query or "table" in query or "book" in query:
        match = re.search(r'(\d+)', query)
        if match:
            num_people = int(match.group(1))
            if num_people <= 50:
                return f"I've noted your booking for {num_people} people! 🗓️"
            else:
                return f"I'm sorry, but our hall only seats up to 50 people."
        else:
            return "How many people would you like to book a table for?"

    service_options = [opt.lower() for opt in kb['store_info'].get('service_options', [])]
    
    if "dine in" in query or "dining in" in query:
        if "dining in" in service_options:
            return "Yes, we offer Dining In! 🍽️ Come visit us!"
        else:
            return "I'm sorry, we currently do not offer Dining In."
            
    if "takeaway" in query or "take out" in query or "carry out" in query:
        if "takeaway" in service_options:
            return "Yes, we offer Takeaway! 🛍️ You can pick up your order."
        else:
            return "I'm sorry, we currently do not offer Takeaway."
            
    if "delivery" in query:
        if "delivery" in service_options:
            return f"Yes, we offer Delivery! 🚗 {kb['policies']['shipping']}"
        else:
            return "I'm sorry, we currently do not offer Delivery."

    return None

# Test Cases
def run_tests():
    print("--- Starting Booking Test ---")
    
    # 1. Valid Booking
    res = get_policy_response("I want to have a booking of 10 people")
    assert "noted your booking" in res
    print("1. Valid Booking: OK")
    
    # 2. Invalid Booking (Over Capacity)
    res = get_policy_response("Book a table for 60 people")
    assert "only seats up to 50" in res
    print("2. Over Capacity: OK")
    
    # 3. Booking Prompt (No number)
    res = get_policy_response("I want to book a table")
    assert "How many people" in res
    print("3. Booking Prompt: OK")

if __name__ == "__main__":
    run_tests()
