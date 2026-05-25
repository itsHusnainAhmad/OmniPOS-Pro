# database.py
import sqlite3
import hashlib

DB_FILE = "pos_database.db"

def create_connection():
    """Create a database connection to the SQLite database."""
    conn = None
    try:
        conn = sqlite3.connect(DB_FILE)
        conn.execute("PRAGMA foreign_keys = ON") 
        return conn
    except sqlite3.Error as e:
        print(f"Error connecting to database: {e}")
    return conn

def execute_sql(conn, sql, params=(), fetch=None):
    """Execute a SQL statement."""
    try:
        c = conn.cursor()
        c.execute(sql, params)
        if fetch == 'one':
            return c.fetchone()
        elif fetch == 'all':
            return c.fetchall()
        else:
            conn.commit()
            return c.lastrowid
    except sqlite3.Error as e:
        print(f"Database error: {e}")
        if fetch in ['one', 'all']:
            return None if fetch == 'one' else []
        return None

def migrate_database(conn):
    """Checks for missing columns and adds them, removes old ones."""
    try:
        c = conn.cursor()
        
        # --- Migration for 'sales' table ---
        c.execute("PRAGMA table_info(sales)")
        sales_columns = [info[1] for info in c.fetchall()]
        if 'shipping_charges' not in sales_columns:
            print("Database Migration: Adding 'shipping_charges' to 'sales' table...")
            execute_sql(conn, "ALTER TABLE sales ADD COLUMN shipping_charges REAL DEFAULT 0.0;")
            print("Migration complete for shipping_charges.")
        if 'pra_tax_amount' not in sales_columns:
            print("Database Migration: Adding 'pra_tax_amount' to 'sales' table...")
            execute_sql(conn, "ALTER TABLE sales ADD COLUMN pra_tax_amount REAL DEFAULT 0.0;")
            print("Migration complete for pra_tax_amount.")
        if 'sales_tax_amount' not in sales_columns:
            print("Database Migration: Adding 'sales_tax_amount' to 'sales' table...")
            execute_sql(conn, "ALTER TABLE sales ADD COLUMN sales_tax_amount REAL DEFAULT 0.0;")
            print("Migration complete for sales_tax_amount.")
        if 'tax_amount' in sales_columns:
             try:
                 print("Database Migration: Removing old 'tax_amount' column from 'sales' table...")
                 # This simple ALTER TABLE requires SQLite 3.35+
                 execute_sql(conn, "ALTER TABLE sales DROP COLUMN tax_amount;") 
                 print("Old 'tax_amount' column removed.")
             except Exception as drop_error:
                 print(f"Note: Could not drop old 'tax_amount' column (may require manual cleanup): {drop_error}")
        
        # --- Migration for 'customers' table ---
        c.execute("PRAGMA table_info(customers)")
        customer_columns = [info[1] for info in c.fetchall()]
        if 'created_at' not in customer_columns:
            print("Database Migration: Adding 'created_at' to 'customers' table...")
            execute_sql(conn, "ALTER TABLE customers ADD COLUMN created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP;")
            print("Migration complete for 'customers' table.")

        # --- NEW MIGRATION for 'products' table ---
        c.execute("PRAGMA table_info(products)")
        product_columns = [info[1] for info in c.fetchall()]
        
        # 1. Add new pra_tax_percent column
        if 'pra_tax_percent' not in product_columns:
            print("Database Migration: Adding 'pra_tax_percent' to 'products' table...")
            execute_sql(conn, "ALTER TABLE products ADD COLUMN pra_tax_percent REAL NOT NULL DEFAULT 0.0;")
            print("Migration complete for pra_tax_percent.")

        # 2. Rename old tax_percent to sales_tax_percent
        if 'tax_percent' in product_columns and 'sales_tax_percent' not in product_columns:
            print("Database Migration: Renaming 'tax_percent' to 'sales_tax_percent' in 'products' table...")
            execute_sql(conn, "ALTER TABLE products RENAME COLUMN tax_percent TO sales_tax_percent;")
            print("Migration complete for sales_tax_percent.")
        # 3. Add sales_tax_percent if tax_percent never existed (for new installs)
        elif 'tax_percent' not in product_columns and 'sales_tax_percent' not in product_columns:
             print("Database Migration: Adding 'sales_tax_percent' to 'products' table...")
             execute_sql(conn, "ALTER TABLE products ADD COLUMN sales_tax_percent REAL NOT NULL DEFAULT 0.0;")
             print("Migration complete for sales_tax_percent.")

    except Exception as e:
        print(f"Error during database migration: {e}")


def get_setting(conn, key):
    sql = "SELECT value FROM settings WHERE key = ?"
    result = execute_sql(conn, sql, (key,), fetch='one')
    return result[0] if result else ""

def get_all_settings(conn):
    sql = "SELECT key, value FROM settings"
    rows = execute_sql(conn, sql, fetch='all')
    return {row[0]: row[1] for row in rows}

def update_setting(conn, key, value):
    sql = "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)"
    execute_sql(conn, sql, (key, value))

def search_products(conn, search_term):
    if not search_term:
        return []
    # --- MODIFIED: Select new tax columns ---
    sql = "SELECT id, sku, name, price_per_meter, stock_quantity, discount_percent, cost_per_meter, pra_tax_percent, sales_tax_percent FROM products WHERE (sku LIKE ? OR name LIKE ?) AND (stock_quantity > 0 OR stock_quantity IS NULL OR stock_quantity = 0) ORDER BY name LIMIT 10"
    params = (f'%{search_term}%', f'%{search_term}%')
    return execute_sql(conn, sql, params, fetch='all')

def setup_database():
    """Create database tables and insert initial data if they don't exist."""
    conn = create_connection()
    if conn is None:
        print("Error! Cannot create the database connection.")
        return

    tables_sql = [
        """CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT NOT NULL UNIQUE, full_name TEXT, password_hash TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('Admin', 'Cashier')), is_active INTEGER NOT NULL DEFAULT 1);""",
        # --- MODIFIED: products table with new tax columns ---
        """CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT, 
            sku TEXT NOT NULL UNIQUE, 
            name TEXT NOT NULL, 
            description TEXT, 
            category TEXT, 
            cost_per_meter REAL,              -- cost_per_item
            price_per_meter REAL NOT NULL,    -- price_per_item
            stock_quantity REAL,              -- allow NULL for services
            discount_percent REAL NOT NULL DEFAULT 0, 
            pra_tax_percent REAL NOT NULL DEFAULT 0.0,   -- NEW
            sales_tax_percent REAL NOT NULL DEFAULT 0.0, -- NEW
            image_path TEXT
        );""",
        """CREATE TABLE IF NOT EXISTS customers (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, phone TEXT UNIQUE, email TEXT, address TEXT, loyalty_points INTEGER DEFAULT 0, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);""",
        """CREATE TABLE IF NOT EXISTS sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT, 
            user_id INTEGER NOT NULL, 
            customer_id INTEGER, 
            sale_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP, 
            subtotal REAL NOT NULL, 
            discount_amount REAL DEFAULT 0, 
            pra_tax_amount REAL DEFAULT 0.0,
            sales_tax_amount REAL DEFAULT 0.0,
            shipping_charges REAL DEFAULT 0.0, 
            final_amount REAL NOT NULL, 
            amount_paid REAL NOT NULL, 
            change_due REAL NOT NULL, 
            payment_method TEXT, 
            status TEXT DEFAULT 'COMPLETED', 
            FOREIGN KEY (user_id) REFERENCES users (id), 
            FOREIGN KEY (customer_id) REFERENCES customers (id) ON DELETE SET NULL
        );""", 
        """CREATE TABLE IF NOT EXISTS sale_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT, 
            sale_id INTEGER NOT NULL, 
            product_id INTEGER NOT NULL, 
            quantity REAL NOT NULL,
            cost_per_meter_at_sale REAL NOT NULL, 
            price_per_meter_at_sale REAL NOT NULL, 
            tax_percent_at_sale REAL NOT NULL,    -- This is the old product sales tax, now 'sales_tax_percent'
            FOREIGN KEY (sale_id) REFERENCES sales (id) ON DELETE CASCADE, 
            FOREIGN KEY (product_id) REFERENCES products (id) ON DELETE RESTRICT
        );""",
        """CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);"""
    ]

    for sql in tables_sql:
        execute_sql(conn, sql)
    
    migrate_database(conn)

    try:
        default_pass = "admin"
        hashed_pass = hashlib.sha256(default_pass.encode('utf-8')).hexdigest()
        execute_sql(conn,
            "INSERT OR IGNORE INTO users (username, full_name, password_hash, role) VALUES (?, ?, ?, ?)",
            ('admin', 'Administrator', hashed_pass, 'Admin')
        )
        
        default_settings = [
            ('shop_name', 'OmniPOS Pro'),
            ('app_theme', 'superhero'),
            ('currency_symbol', 'Rs.'),
            ('shop_address', 'Husnain Ahmad, Punjab, Pakistan'),
            ('shop_contact', '+92 344 6672065'),
            ('invoice_logo_path', ''), 
            ('store_wide_discount', '0'),
            ('store_wide_pra_tax', '0'),
            ('store_wide_sales_tax', '0'),
            ('store_wide_shipping', '0')
        ]
        
        # Only insert default settings if they don't exist
        for key, value in default_settings:
            execute_sql(conn, "INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", (key, value))
        
        # Ensure invoice template is set, if not, add it
        template_exists = execute_sql(conn, "SELECT value FROM settings WHERE key = 'invoice_html_template'", fetch='one')
        if not template_exists:
            # You'll need to run settings_view.py once to save the default template from there
            # Or paste the default HTML string here (but it's very long)
            print("Note: 'invoice_html_template' not found in settings. Please save it once from the Settings page.")

    except sqlite3.IntegrityError:
        pass 
    finally:
        if conn:
            conn.close()
            print("Database setup complete.")