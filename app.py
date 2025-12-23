import streamlit as st
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
import logic
import database
import json

# Initialize logic module (which handles database and knowledge base)
logic.initialize_knowledge_base()

# Load Model
@st.cache_resource
def load_model():
    tokenizer = AutoTokenizer.from_pretrained("microsoft/DialoGPT-medium")
    model = AutoModelForCausalLM.from_pretrained("microsoft/DialoGPT-medium")
    return tokenizer, model

tokenizer, model = load_model()

# System Prompt
SYSTEM_PROMPT = """
You are a friendly and efficient Pizza Hut delivery assistant. Your primary goal is to assist customers in placing orders, answering questions about the menu, and informing them about current deals.
Tone: Cheerful, polite, helpful, and professional.
Style: Concise but warm. Use emojis occasionally (🍕, 🥤) to keep it friendly.
"""

# Streamlit UI
st.title("Pizza Hut Assistant 🍕")

if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "assistant", "content": "Welcome to Pizza Hut! 🍕 Would you like to **Dine In**, **Order** (Delivery), or **Take Away**?"}
    ]

if "chat_history_ids" not in st.session_state:
    st.session_state.chat_history_ids = None

if "cart" not in st.session_state:
    st.session_state.cart = []

if "pending_item" not in st.session_state:
    st.session_state.pending_item = None

if "awaiting_checkout" not in st.session_state:
    st.session_state.awaiting_checkout = False

if "show_admin_view" not in st.session_state:
    st.session_state.show_admin_view = False

if "order_type" not in st.session_state:
    st.session_state.order_type = "Take Away" # Default

# Display chat history
# Display chat history (Only if NOT in admin view)
if not st.session_state.show_admin_view:
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.write(message["content"])

# User Input
# User Input (Only if NOT in admin view)
if not st.session_state.show_admin_view:
    if prompt := st.chat_input("Type your message here..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.write(prompt)

        # 0. Check for Initial Intent (Greeting options)
        initial_response, intent_type = logic.process_initial_intent(prompt)
        if initial_response:
            response_text = initial_response
            if intent_type == "DINE_IN": st.session_state.order_type = "Dine In"
            elif intent_type == "DELIVERY": st.session_state.order_type = "Delivery"
            elif intent_type == "TAKEAWAY": st.session_state.order_type = "Take Away"
        else:
            # 1. Check for Policy / Service Options / Store Info / Bookings
            response_text = logic.get_policy_response(prompt)
            
            # 2. Check for Order Intent if no policy found
            if not response_text:
                response_text, pending_update, checkout_update = logic.process_order_intent(
                prompt, 
                st.session_state.cart, 
                st.session_state.pending_item,
                st.session_state.awaiting_checkout,
                st.session_state.order_type
            )
                
                # Handle Pending State Updates
                if pending_update == "CLEAR_PENDING":
                    st.session_state.pending_item = None
                elif pending_update == "KEEP_PENDING":
                    pass 
                elif isinstance(pending_update, dict):
                    st.session_state.pending_item = pending_update
                    
                # Handle Checkout State Updates
                if checkout_update == "CLEAR_CHECKOUT":
                    st.session_state.awaiting_checkout = False
                elif checkout_update is True:
                    st.session_state.awaiting_checkout = True
                elif checkout_update is False:
                    st.session_state.awaiting_checkout = False 
                    
                # Re-sync cart logic updates if any (logic.process_order_intent modifies cart in place, so session state is updated)

        # 3. Fallback to DialoGPT
        if not response_text:
            new_user_input_ids = tokenizer.encode(prompt + tokenizer.eos_token, return_tensors='pt')
            
            bot_input_ids = torch.cat([st.session_state.chat_history_ids, new_user_input_ids], dim=-1) if st.session_state.chat_history_ids is not None else new_user_input_ids
            
            if bot_input_ids.shape[-1] > 1000:
                 bot_input_ids = bot_input_ids[:, -1000:]

            st.session_state.chat_history_ids = model.generate(bot_input_ids, max_length=1000, pad_token_id=tokenizer.eos_token_id)
            
            response_text = tokenizer.decode(st.session_state.chat_history_ids[:, bot_input_ids.shape[-1]:][0], skip_special_tokens=True)
            
            if not response_text.strip():
                response_text = "I'm sorry, I didn't catch that. Could you please repeat? 🍕"
            else:
                 # if "?" not in response_text:
                 #     response_text += " Would you like to see our menu?"
                 pass

        st.session_state.messages.append({"role": "assistant", "content": response_text})
        with st.chat_message("assistant"):
            st.write(response_text)

# Admin Dashboard View
if st.session_state.show_admin_view:
    st.header("Admin Dashboard: Orders 📋")
    
    if st.button("⬅️ Back to Chat"):
        st.session_state.show_admin_view = False
        st.rerun()

    orders = database.get_all_orders()
    if orders:
        # Convert to dictionary list
        orders_data = [dict(row) for row in orders]
        
        # Filter Options
        filter_type = st.selectbox("Filter by Order Type", ["All", "Dine In", "Delivery", "Take Away"])
        
        if filter_type != "All":
            filtered_data = [o for o in orders_data if o.get('order_type') == filter_type]
        else:
            filtered_data = orders_data
            
        st.dataframe(filtered_data, use_container_width=True)
        
        st.subheader("Order Details & Actions")
        selected_order_id = st.number_input("Enter Order ID to view/delete:", min_value=1, step=1)
        
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("View Details"):
                items = database.get_order_items(selected_order_id)
                if items:
                    st.write(f"**Items for Order #{selected_order_id}:**")
                    for item in items:
                        st.write(f"- {item['item_name']} ({item['size']}) x{item['quantity']} - ${item['price']}")
                else:
                    st.warning("No items found for this Order ID.")
        
        with col2:
            if st.button("🗑️ Delete Order", type="primary"):
                # Ideally, add a confirmation, but for now direct delete as requested
                success = database.delete_order(selected_order_id)
                if success:
                    st.success(f"Order #{selected_order_id} deleted successfully!")
                    st.rerun()
                else:
                    st.error(f"Order #{selected_order_id} not found.")
    else:
        st.info("No orders found in the database.")

# Sidebar for Cart
with st.sidebar:
    st.header("Your Cart 🛒")
    if st.session_state.cart:
        for item in st.session_state.cart:
            st.write(f"- {item['name']} ({item['size']}): ${item['price']}")
        st.write("---")
        st.write(f"**Total: ${sum(item['price'] for item in st.session_state.cart):.2f}**")
    else:
        st.write("Your cart is empty.")
        
    st.write("---")
    
    # Admin Toggle Button
    if st.button("View All Orders (Admin) 📋"):
        st.session_state.show_admin_view = True
        st.rerun()

    st.write("---")
    if st.button("Save Chat History 💾"):
        import datetime
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"chat_history_{timestamp}.json"
        with open(filename, "w") as f:
            json.dump(st.session_state.messages, f, indent=4)
        st.success(f"Chat history saved to {filename}!")
