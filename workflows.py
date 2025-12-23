import re

def handle_dine_in(query, kb):
    """
    Handles Dine In workflow: Checks capacity/booking logic.
    """
    # Simply providing info or checking booking intent
    if "booking" in query or "reservation" in query or "book" in query:
        match = re.search(r'(\d+)', query)
        if match:
             num_people = int(match.group(1))
             if num_people <= 50:
                 return f"Great! I've started a booking for {num_people} people. 🗓️ Please tell me your name and time to confirm.", "BOOKING_STARTED"
             else:
                 return "I'm sorry, our hall only seats up to 50 people. 😔", None
        return "Sure! How many people would you like to book a table for? 🗓️", "BOOKING_PENDING_COUNT"
        
    return "You've selected Dine In! 🍽️ We have a comfortable seating area. Would you like to book a table or just see the menu?", "DINE_IN"

def handle_delivery(query, kb):
    """
    Handles Delivery workflow: Checks shipping policy.
    """
    policy = kb['policies']['shipping']
    return f"You've selected Delivery! 🚗 {policy} Would you like to see the menu to start ordering?", "DELIVERY"

def handle_takeaway(query, kb):
    """
    Handles Takeaway workflow.
    """
    return "You've selected Takeaway! 🛍️ You can order now and pick it up in 20 minutes. Would you like to see the menu?", "TAKEAWAY"
