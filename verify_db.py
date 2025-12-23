import database
import sqlite3
import logic
import os

def verify_integration():
    print("Verifying SQLite Integration...")
    
    # 1. Initialize and Migrate
    print("\n--- Step 1: Initialization & Migration ---")
    if os.path.exists("pizza_hut.db"):
        os.remove("pizza_hut.db") # Start fresh for verification
        print("Removed existing DB for clean test.")
        
    database.init_db()
    database.migrate_from_json()
    print("Database initialized and migrated.")
    
    # 2. Check Menu Items
    print("\n--- Step 2: Checking Menu Items ---")
    menu = database.get_menu()
    total_items = sum(len(items) for items in menu.values())
    print(f"Total menu items in DB: {total_items}")
    
    if total_items > 0:
        print("PASS: Menu items migrated successfully.")
    else:
        print("FAIL: No menu items found.")
        
    # 3. Simulate Order Saving
    print("\n--- Step 3: Simulating Order Save ---")
    cart = [
        {"name": "Margherita", "size": "Medium", "price": 10.99},
        {"name": "Pepsi", "size": "Large", "price": 2.99}
    ]
    total_amount = 13.98
    
    order_id = database.save_order(cart, total_amount, "Dine InTest")
    print(f"Order saved with ID: {order_id}")
    
    # 4. Verify Order Persistence & Type
    print("\n--- Step 4: Verifying Order Persistence & Type ---")
    conn = database.get_db_connection()
    c = conn.cursor()
    
    c.execute("SELECT * FROM orders WHERE id=?", (order_id,))
    order = c.fetchone()
    if order:
        print(f"PASS: Order found. Type: {order['order_type']}")
        if order['order_type'] == "Dine InTest":
             print("PASS: Correct order type saved.")
        else:
             print(f"FAIL: Incorrect order type: {order['order_type']}")
    else:
        print("FAIL: Order not found.")
        
    c.execute("SELECT * FROM order_items WHERE order_id=?", (order_id,))
    items = c.fetchall()
    print(f"Order items found: {len(items)}")
    for item in items:
        print(f" - {item['item_name']} ({item['size']}): {item['price']}")
        
    if len(items) == 2:
        print("PASS: Correct number of order items verified.")
    else:
        print("FAIL: Incorrect number of order items.")
        
    # 5. Verify Deletion
    print("\n--- Step 5: Verifying Order Deletion ---")
    deleted = database.delete_order(order_id)
    if deleted:
        print(f"PASS: Order {order_id} deletion returned True.")
    else:
        print(f"FAIL: Order {order_id} deletion returned False.")
        
    c.execute("SELECT * FROM orders WHERE id=?", (order_id,))
    if not c.fetchone():
        print("PASS: Order successfully removed from DB.")
    else:
        print("FAIL: Order still exists in DB.")
        
    conn.close()

def test_workflows():
    print("\n--- Testing Workflows ---")
    
    # 1. Dine In
    resp, intent = logic.process_initial_intent("I want to dine in")
    if "seating area" in resp:
        print("PASS: Dine In workflow triggering.")
    else:
        print(f"FAIL: Dine In response incorrect: {resp}")
        
    # 2. Take Away
    resp, intent = logic.process_initial_intent("takeaway please")
    if "pick it up" in resp:
        print("PASS: Takeaway workflow triggering.")
    else:
        print(f"FAIL: Takeaway response incorrect: {resp}")

    # 3. Delivery
    resp, intent = logic.process_initial_intent("I want to order for delivery")
    if "Delivery!" in resp:
        print("PASS: Delivery workflow triggering.")
    else:
        print(f"FAIL: Delivery response incorrect: {resp}")

if __name__ == "__main__":
    print("Verifying SQLite Integration & Workflows...")
    logic.initialize_knowledge_base() # Ensure DB is ready
    verify_integration()
    test_workflows()
