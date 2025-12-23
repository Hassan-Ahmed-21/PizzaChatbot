import sqlite3
import json
import os
import datetime

DB_NAME = "pizza_hut.db"

def get_db_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    c = conn.cursor()
    
    # Menu Items Table
    c.execute('''
        CREATE TABLE IF NOT EXISTS menu_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            name TEXT NOT NULL,
            sizes_json TEXT,
            price REAL,
            description TEXT,
            ingredients_json TEXT,
            UNIQUE(name)
        )
    ''') # added price for single-price items
    
    # Orders Table
    c.execute('''
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            total_amount REAL NOT NULL,
            status TEXT DEFAULT 'Pending',
            order_type TEXT DEFAULT 'Take Away'
        )
    ''')
    
    # Check if order_type exists (migration for existing DB)
    try:
        c.execute("SELECT order_type FROM orders LIMIT 1")
    except sqlite3.OperationalError:
        try:
             c.execute("ALTER TABLE orders ADD COLUMN order_type TEXT DEFAULT 'Take Away'")
             print("Migrated DB: Added order_type column.")
        except Exception as e:
             print(f"Error checking/migrating schema: {e}")
    
    # Order Items Table
    c.execute('''
        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            item_name TEXT NOT NULL,
            size TEXT,
            price REAL NOT NULL,
            quantity INTEGER DEFAULT 1,
            FOREIGN KEY (order_id) REFERENCES orders (id)
        )
    ''')
    
    conn.commit()
    conn.close()

def migrate_from_json(json_file_path='knowledgebased.json'):
    if not os.path.exists(json_file_path):
        return
    
    conn = get_db_connection()
    c = conn.cursor()
    
    # Check if menu already populated
    c.execute('SELECT count(*) FROM menu_items')
    if c.fetchone()[0] > 0:
        conn.close()
        return

    with open(json_file_path, 'r') as f:
        data = json.load(f)
        
    menu = data.get('menu', {})
    
    for category, items in menu.items():
        for item in items:
            name = item['name']
            sizes = item.get('sizes')
            sizes_json = json.dumps(sizes) if sizes else None
            price = None
            
            # If no sizes, check if there is a direct price (handle simple items if any, though JSON structure mostly has sizes)
            # Actually, looking at the JSON, single price items like deals might be different, but 'menu' items usually have sizes.
            # Except maybe simple items. Let's look at structure.
            # Deals are separate. 'menu' items seems to have sizes. 
            # Wait, 'deals' is in 'deals' key, not 'menu'. 'menu' has pizzas, starters, drinks, desserts.
            # Check desserts: "Triple Chocolate Brownie" has "sizes": {"Single": 6.99}
            
            description = item.get('description')
            ingredients = item.get('ingredients')
            ingredients_json = json.dumps(ingredients) if ingredients else None
            
            try:
                c.execute('''
                    INSERT OR IGNORE INTO menu_items (category, name, sizes_json, price, description, ingredients_json)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (category, name, sizes_json, price, description, ingredients_json))
            except Exception as e:
                print(f"Error inserting {name}: {e}")
                
    # Also migrate deals if we want them in menu_items or a separate table.
    # For now, let's keep deals in JSON or add them to menu entities?
    # The requirement is just database integration. Let's put deals in menu_items with category 'deals'.
    deals = data.get('deals', [])
    for deal in deals:
         name = deal['name']
         price = deal['price']
         description = deal['description']
         # Deals don't have sizes usually, just fixed price
         try:
            c.execute('''
                INSERT OR IGNORE INTO menu_items (category, name, sizes_json, price, description, ingredients_json)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', ('deals', name, None, price, description, None))
         except Exception as e:
             print(f"Error inserting deal {name}: {e}")

    conn.commit()
    conn.close()

def get_menu():
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM menu_items")
    rows = c.fetchall()
    conn.close()
    
    menu = {}
    for row in rows:
        category = row['category']
        if category not in menu:
            menu[category] = []
        
        item = {
            'name': row['name'],
            'description': row['description'],
        }
        if row['sizes_json']:
            item['sizes'] = json.loads(row['sizes_json'])
        if row['ingredients_json']:
            item['ingredients'] = json.loads(row['ingredients_json'])
        if row['price'] is not None:
             item['price'] = row['price']
             
        menu[category].append(item)
    return menu

def save_order(cart, total_amount, order_type="Take Away"):
    conn = get_db_connection()
    c = conn.cursor()
    
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    c.execute('INSERT INTO orders (timestamp, total_amount, order_type) VALUES (?, ?, ?)', (timestamp, total_amount, order_type))
    order_id = c.lastrowid
    
    for item in cart:
        c.execute('''
            INSERT INTO order_items (order_id, item_name, size, price)
            VALUES (?, ?, ?, ?)
        ''', (order_id, item['name'], item.get('size'), item['price']))
        
    conn.commit()
    conn.close()
    return order_id

def get_all_orders():
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("SELECT id, timestamp, total_amount, status, order_type FROM orders ORDER BY id DESC")
    orders = c.fetchall()
    conn.close()
    return orders

def get_order_items(order_id):
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("SELECT item_name, size, price, quantity FROM order_items WHERE order_id = ?", (order_id,))
    items = c.fetchall()
    conn.close()
    return items

def delete_order(order_id):
    conn = get_db_connection()
    c = conn.cursor()
    # Delete items first due to foreign key
    c.execute("DELETE FROM order_items WHERE order_id = ?", (order_id,))
    c.execute("DELETE FROM orders WHERE id = ?", (order_id,))
    deleted = c.rowcount > 0
    conn.commit()
    conn.close()
    return deleted
