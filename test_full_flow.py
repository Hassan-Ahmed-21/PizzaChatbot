import logic
import database
import os

# Note: logic.py runs init on import, so DB is ready.

def test_menu_loading():
    print("Testing Menu Loading...")
    menu = logic.kb['menu']
    assert 'pizzas' in menu
    assert len(menu['pizzas']) > 0
    print("PASS: Menu loaded from DB/JSON.")

def test_policy_response():
    print("Testing Policy Response...")
    # Test Policy
    assert "cannot accept returns" in logic.get_policy_response("return policy")
    # Test Capacity
    assert "seats up to 50" in logic.get_policy_response("capacity")
    # Test Booking
    assert "noted your booking" in logic.get_policy_response("book for 5 people")
    print("PASS: Policy responses correct.")

def test_order_flow_and_persistence():
    print("Testing Order Flow and Persistence...")
    
    # Setup
    cart = []
    pending = None
    checkout = False
    
    # 1. Add Item
    response, pending, checkout = logic.process_order_intent("add Margherita", cart, pending, checkout)
    # Expecting size prompt
    assert "What size" in response
    assert pending is not None
    assert pending['name'] == "Margherita"
    
    # 2. Select Size
    response, pending, checkout = logic.process_order_intent("Medium", cart, pending, checkout)
    assert "Added Medium Margherita" in response
    assert pending == "CLEAR_PENDING" # or None depending on implementation, logic returns "CLEAR_PENDING" string
    assert len(cart) == 1
    assert cart[0]['size'] == 'Medium'
    
    # 3. Checkout Intent
    response, pending, checkout = logic.process_order_intent("checkout", cart, None, False)
    assert "Total: $10.99" in response
    assert checkout is True
    
    # 4. Confirm Checkout (Saves to DB)
    # logic.py saves to DB inside process_order_intent when "yes" and awaiting_checkout
    
    # Get current order count
    conn = database.get_db_connection()
    c = conn.cursor()
    c.execute("SELECT count(*) FROM orders")
    start_count = c.fetchone()[0]
    conn.close()
    
    response, pending, checkout = logic.process_order_intent("yes", cart, None, True)
    assert "placed and saved" in response
    assert checkout == "CLEAR_CHECKOUT"
    assert len(cart) == 0 # Cart cleared
    
    # Verify DB increment
    conn = database.get_db_connection()
    c = conn.cursor()
    c.execute("SELECT count(*) FROM orders")
    end_count = c.fetchone()[0]
    conn.close()
    
    assert end_count == start_count + 1
    print("PASS: Order flow and persistence verified.")

def test_conversational_improvements():
    print("Testing Conversational Improvements...")
    # 1. Generic Pizza Query
    response, _, _ = logic.process_order_intent("I want pizza", [], None, False)
    assert "Here are some options" in response
    assert "Margherita" in response
    print("PASS: Generic pizza query handled.")
    
    # 2. Complete Order Trigger
    cart = [{"name": "Margherita", "size": "Medium", "price": 10.99}]
    response, _, checkout = logic.process_order_intent("That's the complete order", cart, None, False)
    assert "Here is your order" in response
    assert checkout is True
    print("PASS: 'Complete order' triggered checkout.")

def run_tests():
    try:
        test_menu_loading()
        test_policy_response()
        test_order_flow_and_persistence()
        test_conversational_improvements()
        print("\nALL TESTS PASSED!")
    except AssertionError as e:
        print(f"\nTEST FAILED: {e}")
    except Exception as e:
        print(f"\nERROR: {e}")

if __name__ == "__main__":
    run_tests()
