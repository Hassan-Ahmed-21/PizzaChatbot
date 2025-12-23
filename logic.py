import json
import re
import database
import workflows

# Initialize Database (safe to call multiple times)
def initialize_knowledge_base():
    database.init_db()
    database.migrate_from_json()

# Call it on import to ensure kb is ready (or let app call it? App calls it.)
# But kb is needed for other functions immediately?
# The functions use `kb` which is defined below.
# If I don't call it here, `kb = load_knowledge_base()` might fail if DB isn't ready?
# load_knowledge_base calls database.get_menu().
# So DB must be ready.
initialize_knowledge_base()

# Load Knowledge Base
def load_knowledge_base():
    with open('knowledgebased.json', 'r') as f:
        kb_data = json.load(f)
    
    # Load Menu from DB
    db_menu = database.get_menu()
    if db_menu:
        kb_data['menu'] = db_menu
    
    return kb_data

kb = load_knowledge_base()

# Flatten menu for easy lookup
def flatten_menu(menu):
    items = {}
    for category, item_list in menu.items():
        for item in item_list:
            items[item['name'].lower()] = item
    return items

menu_items = flatten_menu(kb['menu'])

# Helper function to find policy info
def get_policy_response(query):
    query = query.lower()
    if "return" in query:
        return kb['policies']['returns']
    elif "refund" in query:
        return kb['policies']['refunds']
    elif "cancellation" in query:
        return kb['policies']['cancellation']
    elif "shipping" in query: 
        return kb['policies']['shipping']
    
    # Store Info / Capacity Check
    if "hall" in query or "capacity" in query or "seats" in query or "sitting" in query or "big" in query:
        if "hall" in query or "store" in query or "place" in query or "capacity" in query or "seats" in query:
             return kb['store_info'].get('seating_capacity', "We have a comfortable dining area.")
    
    # Booking / Reservation Check
    if "booking" in query or "reservation" in query or "table" in query or "book" in query:
        # Extract number of people
        match = re.search(r'(\d+)', query)
        if match:
            num_people = int(match.group(1))
            if num_people <= 50:
                return f"I've noted your booking for {num_people} people! 🗓️ We look forward to seeing you. Is there anything else I can help with? 🍕"
            else:
                return f"I'm sorry, but our hall only seats up to 50 people. We cannot accommodate {num_people} people at this time. 😔"
        else:
            return "I can help with that! How many people would you like to book a table for? 🗓️"

    # Service Options Check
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
            
    if "delivery" in query or "order" in query:
        if "delivery" in service_options:
            return workflows.handle_delivery(query, kb)[0]
        else:
            return "I'm sorry, we currently do not offer Delivery."

    return None

# Order Management Logic
def process_order_intent(query, cart, pending_item=None, awaiting_checkout=False):
    query = query.lower()
    response = ""
    
    # 0. Handle Pending Item
    if pending_item:
        matched_size = None
        available_sizes = pending_item['sizes'].keys()
        
        for size_key in available_sizes:
            if size_key.lower() in query:
                matched_size = size_key
                break
        
        if not matched_size:
             if "small" in query and "Small" in available_sizes: matched_size = "Small"
             elif "medium" in query and "Medium" in available_sizes: matched_size = "Medium"
             elif "large" in query and "Large" in available_sizes: matched_size = "Large"

        if matched_size:
            price = pending_item['sizes'][matched_size]
            cart_item = {
                "name": pending_item['name'],
                "price": price,
                "size": matched_size
            }
            cart.append(cart_item)
            return f"Added {matched_size} {pending_item['name']} to your cart! 🛒 Anything else?", "CLEAR_PENDING", False
        else:
            if "cancel" in query:
                return "Cancelled adding item. What else can I do for you? 🍕", "CLEAR_PENDING", False
            return f"Please select a valid size for {pending_item['name']}: {', '.join(available_sizes)}", "KEEP_PENDING", False

    # 0.5 Handle Checkout Confirmation
    if awaiting_checkout:
        if query.strip() == "yes":
            total = sum(item['price'] for item in cart)
            order_id = database.save_order(cart, total, order_type)
            cart.clear() # Clear cart IN PLACE
            return f"Thank you! Your order #{order_id} ({order_type}) has been placed. 🍕", None, "CLEAR_CHECKOUT"
        elif query.strip() in ["no", "cancel"]:
            return "Order cancelled. You can continue adding items or start over. 🍕", None, "CLEAR_CHECKOUT"
        else:
            return "Please answer 'yes' to confirm or 'no' to cancel. 🍕", None, True

    # 1. Check for "menu" or "yes" (Contextual)
    if "menu" in query or (query.strip() == "yes" and not awaiting_checkout):
        menu_text = "Here is our menu:\n\n"
        for category, items in kb['menu'].items():
            menu_text += f"**{category.capitalize()}:**\n"
            for item in items:
                menu_text += f"- {item['name']}\n"
            menu_text += "\n"
        menu_text += "What would you like? 🍕"
        return menu_text, None, False

    # 1.5 Check for generic "pizza" query (if no specific item found yet)
    # Move this BEFORE item check? No, item check is specific.
    # But if I say "I want pizza", item check fails.
    # So I add it here.
    if "pizza" in query and "hut" not in query: # Avoid "Pizza Hut" greeting
        # Check if we found a specific item later? 
        # Actually, let's look for specific items first (step 4).
        # If no specific item found, THEN fallback to generic pizza menu.
        pass # Handle this after step 4 if no item found.

    # 2. Check for "checkout" / "complete order"
    if "checkout" in query or "bill" in query or "total" in query or "complete order" in query or "finish order" in query:
        if not cart:
            return "Your cart is empty. Would you like to order something? 🍕", None, False
        total = sum(item['price'] for item in cart)
        cart_list = "\n".join([f"- {item['name']} ({item.get('size', 'Regular')}): ${item['price']}" for item in cart])
        return f"Here is your order:\n{cart_list}\n\nTotal: ${total:.2f}\n\nReady to place the order?", None, True 
    
    # 3. Check for "No" or completion indicators
    if query.strip() in ["no", "nothing", "that's all", "thats all", "done", "nope"]:
        if cart:
            total = sum(item['price'] for item in cart)
            cart_list = "\n".join([f"- {item['name']} ({item.get('size', 'Regular')}): ${item['price']}" for item in cart])
            return f"Great! Here is your final order:\n{cart_list}\n\nTotal: ${total:.2f}\n\nWould you like to confirm this order? 🍕", None, True 
        else:
            return "Alright! Let me know if you change your mind. 🍕", None, False

    # 4. Check for "add" intent
    found_item = None
    for name, item in menu_items.items():
        if name in query:
            found_item = item
            break
    
    if found_item:
        if "remove" in query or "delete" in query:
            for i, cart_item in enumerate(cart):
                if cart_item['name'] == found_item['name']:
                    cart.pop(i)
                    return f"Removed {found_item['name']} from your cart.", None, False
            return f"{found_item['name']} was not in your cart.", None, False
        else:
            if 'sizes' in found_item:
                matched_size = None
                available_sizes = found_item['sizes'].keys()
                
                for size_key in available_sizes:
                    if size_key.lower() in query:
                        matched_size = size_key
                        break
                
                if not matched_size:
                     if "small" in query and "Small" in available_sizes: matched_size = "Small"
                     elif "medium" in query and "Medium" in available_sizes: matched_size = "Medium"
                     elif "large" in query and "Large" in available_sizes: matched_size = "Large"

                if matched_size:
                    price = found_item['sizes'][matched_size]
                    cart_item = {
                        "name": found_item['name'],
                        "price": price,
                        "size": matched_size
                    }
                    cart.append(cart_item)
                    return f"Added {matched_size} {found_item['name']} to your cart! 🛒 Anything else?", None, False
                else:
                    return f"What size/count would you like for the {found_item['name']}? ({', '.join(available_sizes)}) 🍕", found_item, False
            else:
                cart_item = {
                    "name": found_item['name'],
                    "price": found_item['price'],
                    "size": "Regular"
                }
                cart.append(cart_item)
                return f"Added {found_item['name']} to your cart! 🛒 Anything else?", None, False

    # 5. Generic "Pizza" check (if no specific item match)
    if "pizza" in query and "hut" not in query:
         pizzas = kb['menu'].get('pizzas', [])
         pizza_names = [p['name'] for p in pizzas]
         return f"We have delicious pizzas! 🍕 Here are some options: {', '.join(pizza_names)}. Which one would you like?", None, False

    if "pizza" in query and "hut" not in query:
         pizzas = kb['menu'].get('pizzas', [])
         pizza_names = [p['name'] for p in pizzas]
         return f"We have delicious pizzas! 🍕 Here are some options: {', '.join(pizza_names)}. Which one would you like?", None, False

    return None, None, False

def process_initial_intent(query):
    query = query.lower()
    
    if "dine in" in query:
        return workflows.handle_dine_in(query, kb)
        
    if "takeaway" in query or "take away" in query:
        return workflows.handle_takeaway(query, kb)
        
    if "order" in query or "delivery" in query:
        return workflows.handle_delivery(query, kb)
        
    return None, None
