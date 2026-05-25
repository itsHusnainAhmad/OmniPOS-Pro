import sqlite3
import os

db_path = r"c:\Users\Toshiba\Desktop\Mortals_New_Approach\First Pos\pos_database.db"

if os.path.exists(db_path):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    print("Clearing database tables...")
    
    # Delete transaction data
    cursor.execute("DELETE FROM sale_items")
    cursor.execute("DELETE FROM sales")
    
    # Delete inventory and customer data
    cursor.execute("DELETE FROM products")
    cursor.execute("DELETE FROM customers")
    
    # Reset auto-increment counters
    cursor.execute("DELETE FROM sqlite_sequence WHERE name IN ('sale_items', 'sales', 'products', 'customers')")
    
    conn.commit()
    conn.close()
    print("Database cleared successfully. (Admin user and Settings preserved)")
else:
    print("Database not found.")
