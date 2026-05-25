import sqlite3
import os

db_path = r"c:\Users\Toshiba\Desktop\Mortals_New_Approach\First Pos\pos_database.db"

if os.path.exists(db_path):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    updates = [
        ('shop_name', 'OmniPOS Pro'),
        ('shop_address', 'Punjab, Pakistan'),
        ('shop_contact', '+92 344 6672065'),
        ('receipt_thank_you', 'THANK YOU FOR VISITING OMNIPOS PRO!'),
        ('receipt_policy_title', 'CANCELLATION & REFUND POLICY'),
        ('receipt_policy_1', 'Service once provided is non-refundable.'),
        ('receipt_policy_2', 'Advanced bookings must be cancelled 24h prior to the scheduled time.'),
        ('shop_whatsapp', '+92 344 6672065'),
        ('shop_web_email', 'ha2506267@gmail.com')
    ]
    
    for key, value in updates:
        cursor.execute("UPDATE settings SET value = ? WHERE key = ?", (value, key))
        # If key doesn't exist, insert it
        if cursor.rowcount == 0:
            cursor.execute("INSERT INTO settings (key, value) VALUES (?, ?)", (key, value))
            
    conn.commit()
    conn.close()
    print("Database settings updated for branding.")
else:
    print("Database not found.")
