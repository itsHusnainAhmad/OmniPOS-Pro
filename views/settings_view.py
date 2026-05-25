# views/settings_view.py
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import ttkbootstrap as tb
from ttkbootstrap.scrolled import ScrolledText
import database
# --- REMOVED: Import of DEFAULT_INVOICE_TEMPLATE is no longer needed ---
import shutil
import os
import datetime
import hashlib
import sqlite3

class SettingsView(ttk.Frame):
    def __init__(self, parent, app_instance):
        super().__init__(parent, padding=20)
        self.parent = parent
        self.app = app_instance
        self.db_conn = self.app.db_conn
        
        self.parent.add(self, text="Settings")

        notebook = ttk.Notebook(self)
        notebook.pack(fill=tk.BOTH, expand=True, pady=(0, 10))

        # --- Frames for the tabs ---
        # --- REMOVED: invoice_frame ---
        user_frame = ttk.Frame(notebook, padding=10)
        
        # --- REMOVED: Adding invoice_frame to notebook ---
        notebook.add(user_frame, text="Employee Management")
        
        # --- REMOVED: Calling setup_invoice_settings ---
        self.setup_user_management(user_frame)

        # --- MODIFIED: Updated Developer Credit ---
        ttk.Label(self, text="Developed by Husnain Ahmad © 2026", style="secondary.TLabel").pack(side=tk.BOTTOM)

    # --- REMOVED: Entire setup_invoice_settings function ---
    # --- REMOVED: Entire save_invoice_settings function ---
    # --- REMOVED: Entire reset_invoice_template function ---

    def setup_user_management(self, parent_frame):
        top_frame = ttk.Frame(parent_frame); top_frame.pack(fill=tk.X, pady=5)
        ttk.Label(top_frame, text="Employee Accounts", font=("Helvetica", 16, "bold")).pack(side=tk.LEFT)
        button_frame = ttk.Frame(top_frame); button_frame.pack(side=tk.RIGHT)
        ttk.Button(button_frame, text="Add Employee", command=self.open_user_form, style="info.TButton").pack(side=tk.LEFT, padx=5, ipady=5)
        ttk.Button(button_frame, text="Edit Employee", command=self.open_user_form_edit, style="warning.TButton").pack(side=tk.LEFT, padx=5, ipady=5)
        ttk.Button(button_frame, text="Delete Selected", command=self.delete_user, style="danger.TButton").pack(side=tk.LEFT, padx=5, ipady=5)
        tree_frame = ttk.Frame(parent_frame); tree_frame.pack(fill=tk.BOTH, expand=True, pady=(10,0))
        tree_scroll = ttk.Scrollbar(tree_frame); tree_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        cols = ('id', 'username', 'full_name', 'role', 'active'); self.user_tree = ttk.Treeview(tree_frame, columns=cols, show='headings', yscrollcommand=tree_scroll.set, selectmode="extended")
        for col in cols: self.user_tree.heading(col, text=col.replace('_', ' ').title())
        self.user_tree.column('id', width=50, anchor=tk.CENTER); self.user_tree.column('username', width=150); self.user_tree.column('full_name', width=200); self.user_tree.column('role', width=100, anchor=tk.CENTER); self.user_tree.column('active', width=80, anchor=tk.CENTER)
        self.user_tree.pack(fill=tk.BOTH, expand=True); tree_scroll.config(command=self.user_tree.yview)
        self.load_users()

    def load_users(self):
        [self.user_tree.delete(i) for i in self.user_tree.get_children()]
        users = database.execute_sql(self.db_conn, "SELECT id, username, full_name, role, is_active FROM users", fetch='all')
        if users:
            for user in users: self.user_tree.insert("", tk.END, values=(user[0], user[1], user[2], user[3], 'Yes' if user[4] else 'No'))

    def open_user_form(self, edit=False, user_data=None):
        title = "Edit Employee" if edit else "Add New Employee"
        win = tb.Toplevel(self)
        win.title(title)
        win.transient(self); win.grab_set(); win.resizable(False, False)
        
        form_frame = ttk.Frame(win, padding=20); form_frame.pack(expand=True, fill=tk.BOTH)
        fields = ['username', 'full_name', 'password', 'role', 'is_active']; entries = {}
        for i, field in enumerate(fields):
            ttk.Label(form_frame, text=f"{field.replace('_',' ').title()}:").grid(row=i, column=0, padx=10, pady=8, sticky='w')
            if field == 'role': entry = ttk.Combobox(form_frame, values=['Admin', 'Cashier'], width=28, state="readonly"); entry.set('Cashier' if not user_data else user_data.get('role', 'Cashier'))
            elif field == 'is_active': entry = ttk.Combobox(form_frame, values=['Yes', 'No'], width=28, state="readonly"); entry.set('Yes' if not user_data or user_data.get('is_active') == 1 else 'No')
            else: entry = ttk.Entry(form_frame, width=30);
            if user_data and field != 'password': entry.insert(0, user_data.get(field, ''))
            entry.grid(row=i, column=1, padx=10, pady=8); entries[field] = entry
        
        if edit: ttk.Label(form_frame, text="(Leave password blank to keep unchanged)", style="secondary.TLabel").grid(row=2, column=2, padx=5, sticky='w')
        
        save_cmd = lambda: self.save_user(entries, win, item_id=user_data.get('id') if user_data else None)
        ttk.Button(form_frame, text="Save Employee", command=save_cmd, style="success.TButton").grid(row=len(fields), columnspan=3, pady=20, ipady=5)

    def open_user_form_edit(self):
        selected_items = self.user_tree.selection()
        if not selected_items: messagebox.showwarning("No Selection", "Please select a user to edit."); return
        if len(selected_items) > 1: messagebox.showwarning("Multiple Items", "Please select only one user to edit."); return
        item_values = self.user_tree.item(selected_items[0], 'values'); user_id = item_values[0]
        user_db_data = database.execute_sql(self.db_conn, "SELECT id, username, full_name, role, is_active FROM users WHERE id=?", (user_id,), fetch='one')
        if user_db_data: fields = ['id', 'username', 'full_name', 'role', 'is_active']; data_dict = dict(zip(fields, user_db_data)); self.open_user_form(edit=True, user_data=data_dict)
        else: messagebox.showerror("Error", "Could not find user data.")

    def save_user(self, entries, win, item_id=None):
        vals = {field: entry.get() for field, entry in entries.items()};
        if not all([vals['username'], vals['full_name'], vals['role']]): messagebox.showerror("Error", "Username, Full Name, and Role are required.", parent=win); return
        if not item_id and not vals['password']: messagebox.showerror("Error", "Password is required for new employees.", parent=win); return
        is_active_val = 1 if vals['is_active'] == 'Yes' else 0
        try:
            if item_id:
                if vals['password']: 
                    pwd_hash = hashlib.sha256(vals['password'].encode('utf-8')).hexdigest()
                    sql = "UPDATE users SET username=?, full_name=?, password_hash=?, role=?, is_active=? WHERE id=?"
                    params = (vals['username'], vals['full_name'], pwd_hash, vals['role'], is_active_val, item_id)
                else: 
                    sql = "UPDATE users SET username=?, full_name=?, role=?, is_active=? WHERE id=?"
                    params = (vals['username'], vals['full_name'], vals['role'], is_active_val, item_id)
            else: 
                pwd_hash = hashlib.sha256(vals['password'].encode('utf-8')).hexdigest()
                sql = "INSERT INTO users (username, full_name, password_hash, role, is_active) VALUES (?, ?, ?, ?, ?)"
                params = (vals['username'], vals['full_name'], pwd_hash, vals['role'], is_active_val)
            
            database.execute_sql(self.db_conn, sql, params)
            messagebox.showinfo("Success", "Employee account saved.", parent=win)
            win.destroy()
            self.load_users()
        except sqlite3.IntegrityError: 
            messagebox.showerror("Error", "That username already exists.", parent=win)
        except Exception as e: 
            messagebox.showerror("Error", f"An error occurred: {e}", parent=win)
    
    def delete_user(self):
        selected_items = self.user_tree.selection()
        if not selected_items: messagebox.showwarning("No Selection", "Please select one or more users to delete."); return
        current_user_db_id = self.app.current_user_id
        ids_to_delete = [self.user_tree.item(item_id, 'values')[0] for item_id in selected_items]
        
        if str(current_user_db_id) in ids_to_delete: 
            messagebox.showerror("Error", "You cannot delete your own currently logged-in account.")
            return
            
        if messagebox.askyesno("Confirm Deletion", f"Are you sure you want to permanently delete {len(selected_items)} user(s)?"):
            try: 
                placeholders = ', '.join('?' for _ in ids_to_delete)
                sql = f"DELETE FROM users WHERE id IN ({placeholders})"
                database.execute_sql(self.db_conn, sql, ids_to_delete)
                self.load_users()
                messagebox.showinfo("Success", f"{len(ids_to_delete)} user(s) deleted.")
            except Exception as e: 
                messagebox.showerror("Error", f"An error occurred during deletion: {e}")