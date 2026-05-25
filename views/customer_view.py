# views/customer_view.py
import tkinter as tk
from tkinter import ttk, messagebox
import database
import sqlite3
import datetime # <-- Added for timestamp

class CustomerView(ttk.Frame):
    def __init__(self, parent, app_instance):
        super().__init__(parent, padding=app_instance.get_scaled_size(20))
        self.parent = parent
        self.app = app_instance
        self.db_conn = self.app.db_conn
        # --- MODIFIED: Tab Name ---
        self.parent.add(self, text="Customers") 
        self.card_widgets = []
        self._after_id = None
        self.selected_customers = {}
        self.form_window = None

        # --- NEW: Check and add 'created_at' column if missing ---
        self._migrate_customer_table() 

        # --- Main Layout Grid ---
        self.rowconfigure(1, weight=1)
        self.columnconfigure(0, weight=1)

        # --- Top Controls Frame ---
        controls_frame = ttk.Frame(self)
        controls_frame.grid(row=0, column=0, sticky="ew", pady=(0, self.app.get_scaled_size(15)))
        controls_frame.columnconfigure(1, weight=1)

        # --- MODIFIED: Main Title ---
        ttk.Label(controls_frame, text="Customer Management", font=self.app.get_scaled_font(18, "bold")).grid(row=0, column=0, sticky="w")
        
        search_and_buttons_frame = ttk.Frame(controls_frame)
        search_and_buttons_frame.grid(row=0, column=2, sticky="e")

        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *args: self.filter_customers())
        search_entry = ttk.Entry(search_and_buttons_frame, textvariable=self.search_var, font=self.app.get_scaled_font(11), width=35)
        search_entry.pack(side=tk.LEFT, ipady=self.app.get_scaled_size(4), padx=(0, self.app.get_scaled_size(10)))

        crud_buttons = ttk.Frame(search_and_buttons_frame)
        crud_buttons.pack(side=tk.LEFT)
        self.delete_selected_btn = ttk.Button(crud_buttons, text="Delete Selected", command=self.delete_selected_customers, style="danger.TButton", state="disabled")
        self.delete_selected_btn.pack(side=tk.LEFT, padx=self.app.get_scaled_size(2))
        self.history_selected_btn = ttk.Button(crud_buttons, text="View History", command=self.view_selected_customer_history, style="info.TButton", state="disabled")
        self.history_selected_btn.pack(side=tk.LEFT, padx=self.app.get_scaled_size(2))
        # --- MODIFIED: Add Button Text ---
        ttk.Button(crud_buttons, text="Add New Customer", command=self.open_customer_form, style="success.TButton").pack(side=tk.LEFT, padx=self.app.get_scaled_size(2))
        
        # --- Scrollable Frame for Customer Cards ---
        canvas_container = ttk.Frame(self)
        canvas_container.grid(row=1, column=0, sticky="nsew")
        canvas_container.rowconfigure(0, weight=1)
        canvas_container.columnconfigure(0, weight=1)

        self.canvas = tk.Canvas(canvas_container, highlightthickness=0, background=self.app.style.colors.bg)
        scrollbar = ttk.Scrollbar(canvas_container, orient="vertical", command=self.canvas.yview)
        self.card_container = ttk.Frame(self.canvas)

        self.canvas.configure(yscrollcommand=scrollbar.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.canvas_window = self.canvas.create_window((0, 0), window=self.card_container, anchor="nw")

        self.card_container.bind("<Configure>", self._on_frame_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        self.bind_mousewheel(self)
        
        self.filter_customers()

    # --- NEW: Function to add 'created_at' column ---
    def _migrate_customer_table(self):
        """Checks if 'created_at' column exists in customers table and adds it if not."""
        try:
            cursor = self.db_conn.cursor()
            cursor.execute("PRAGMA table_info(customers)")
            columns = [info[1] for info in cursor.fetchall()]
            if 'created_at' not in columns:
                print("Database Migration: Adding 'created_at' to 'customers' table...")
                # Add column with default as current timestamp for existing rows (optional, could be NULL)
                database.execute_sql(self.db_conn, 
                    "ALTER TABLE customers ADD COLUMN created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP;")
                # Update existing NULLs if needed, though default might handle it on creation
                # database.execute_sql(self.db_conn, "UPDATE customers SET created_at = CURRENT_TIMESTAMP WHERE created_at IS NULL;")
                print("Migration complete for 'customers' table.")
        except Exception as e:
            print(f"Error during customers table migration: {e}")

    def bind_mousewheel(self, widget):
        widget.bind('<MouseWheel>', self._on_mousewheel)
        for child in widget.winfo_children():
            self.bind_mousewheel(child)
            
    def _on_mousewheel(self, event):
        self.canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        self.canvas.update_idletasks()

    def _on_canvas_configure(self, event):
        self.canvas.itemconfig(self.canvas_window, width=event.width)
        if self._after_id:
            self.after_cancel(self._after_id)
        self._after_id = self.after(50, self._reflow_cards)

    def _on_frame_configure(self, event):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _create_customer_card(self, parent, customer_data):
        # Assuming 'created_at' might be added later or might be None initially
        c_id, name, phone, email, address, loyalty_points = customer_data[:6] 
        
        card = ttk.Frame(parent, style="primary.TFrame", padding=self.app.get_scaled_size(10), relief="solid", borderwidth=1)
        card.columnconfigure(1, weight=1)

        self.selected_customers[c_id] = tk.BooleanVar()
        chk = ttk.Checkbutton(card, variable=self.selected_customers[c_id], style="primary.TCheckbutton", command=self._update_bulk_buttons_state)
        chk.grid(row=0, column=0, sticky="nw", padx=(0, self.app.get_scaled_size(5)))
        
        name_label = ttk.Label(card, text=name or "N/A", font=self.app.get_scaled_font(11, "bold"), style="inverse-primary.TLabel", wraplength=self.app.get_scaled_size(250))
        name_label.grid(row=0, column=1, sticky="w", pady=(0, self.app.get_scaled_size(5)))
        
        details_frame = ttk.Frame(card, style="primary.TFrame")
        details_frame.grid(row=1, column=0, columnspan=2, sticky="ew", padx=(self.app.get_scaled_size(5),0))
        details_frame.columnconfigure(1, weight=1)
        
        detail_font = self.app.get_scaled_font(9)
        bold_detail_font = self.app.get_scaled_font(9, "bold")

        ttk.Label(details_frame, text="Phone:", font=bold_detail_font, style="inverse-primary.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(details_frame, text=phone or "N/A", style="inverse-primary.TLabel", font=detail_font).grid(row=0, column=1, sticky="w", padx=self.app.get_scaled_size(5))
        ttk.Label(details_frame, text="Address:", font=bold_detail_font, style="inverse-primary.TLabel").grid(row=1, column=0, sticky="w")
        ttk.Label(details_frame, text=address or "N/A", style="inverse-primary.TLabel", wraplength=self.app.get_scaled_size(220), font=detail_font).grid(row=1, column=1, sticky="w", padx=self.app.get_scaled_size(5))
        ttk.Label(details_frame, text="Loyalty:", font=bold_detail_font, style="inverse-primary.TLabel").grid(row=2, column=0, sticky="w")
        ttk.Label(details_frame, text=str(loyalty_points) if loyalty_points is not None else "0", style="inverse-primary.TLabel", font=detail_font).grid(row=2, column=1, sticky="w", padx=self.app.get_scaled_size(5))

        button_frame = ttk.Frame(card, style="primary.TFrame")
        button_frame.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(self.app.get_scaled_size(10), 0))
        button_frame.columnconfigure((0, 1, 2), weight=1)
        
        edit_cmd = lambda data=customer_data: self.open_customer_form_edit(data)
        delete_cmd = lambda c_id=c_id: self.delete_single_customer(c_id)
        history_cmd = lambda data=customer_data: self.view_customer_history(data)
        
        padx = self.app.get_scaled_size(2)
        ttk.Button(button_frame, text="View History", command=history_cmd, style="info.TButton").grid(row=0, column=0, sticky="ew", padx=(0, padx))
        ttk.Button(button_frame, text="Edit", command=edit_cmd, style="warning.TButton").grid(row=0, column=1, sticky="ew", padx=padx)
        ttk.Button(button_frame, text="Delete", command=delete_cmd, style="danger.TButton").grid(row=0, column=2, sticky="ew", padx=(padx, 0))
        
        self.bind_mousewheel(card)
        return card

    def _reflow_cards(self):
        canvas_width = self.canvas.winfo_width()
        card_width = self.app.get_scaled_size(320)
        padding = self.app.get_scaled_size(15)
        num_columns = max(1, canvas_width // (card_width + padding))

        for i, card in enumerate(self.card_widgets):
            row, col = divmod(i, num_columns)
            card.grid(row=row, column=col, padx=self.app.get_scaled_size(5), pady=self.app.get_scaled_size(5), sticky="nsew")

        for c in range(num_columns):
            self.card_container.columnconfigure(c, weight=1, minsize=card_width - padding)
        
        self.card_container.update_idletasks()
        self.canvas.config(scrollregion=self.canvas.bbox("all"))

    def filter_customers(self):
        for widget in self.card_widgets: widget.destroy()
        self.card_widgets.clear()
        self.selected_customers.clear()

        search_term = self.search_var.get()
        # Include created_at in the SELECT statement
        query = "SELECT id, name, phone, email, address, loyalty_points, created_at FROM customers WHERE name LIKE ? OR phone LIKE ? OR address LIKE ? ORDER BY name"
        params = (f'%{search_term}%', f'%{search_term}%', f'%{search_term}%')
        customers = database.execute_sql(self.db_conn, query, params, fetch='all')
        
        if customers:
            for customer in customers:
                card = self._create_customer_card(self.card_container, customer)
                self.card_widgets.append(card)
        
        self._reflow_cards()
        self._update_bulk_buttons_state()

    def _update_bulk_buttons_state(self):
        selected_count = sum(var.get() for var in self.selected_customers.values())
        self.delete_selected_btn.config(state="normal" if selected_count > 0 else "disabled")
        self.history_selected_btn.config(state="normal" if selected_count == 1 else "disabled")

    def delete_selected_customers(self):
        ids_to_delete = [cid for cid, var in self.selected_customers.items() if var.get()]
        if not ids_to_delete:
            messagebox.showwarning("No Selection", "Please select customers using the checkboxes to delete.") # Renamed
            return

        if messagebox.askyesno("Confirm Deletion", f"Are you sure you want to permanently delete {len(ids_to_delete)} selected customer(s)?"): # Renamed
            try:
                placeholders = ', '.join('?' for _ in ids_to_delete)
                database.execute_sql(self.db_conn, f"DELETE FROM customers WHERE id IN ({placeholders})", ids_to_delete)
                self.filter_customers()
                messagebox.showinfo("Success", f"{len(ids_to_delete)} customer(s) deleted.") # Renamed
            except Exception as e:
                messagebox.showerror("Error", f"An error occurred during deletion: {e}")

    def delete_single_customer(self, customer_id):
        customer_info = database.execute_sql(self.db_conn, "SELECT name FROM customers WHERE id = ?", (customer_id,), fetch='one')
        customer_name = customer_info[0] if customer_info else "the selected customer" # Renamed
        if messagebox.askyesno("Confirm Deletion", f"Are you sure you want to permanently delete '{customer_name}'?"):
            try:
                database.execute_sql(self.db_conn, "DELETE FROM customers WHERE id = ?", (customer_id,))
                self.filter_customers()
            except Exception as e:
                messagebox.showerror("Error", f"An error occurred during deletion: {e}")

    def open_customer_form(self, edit_mode=False, initial_data=None):
        if self.form_window and self.form_window.winfo_exists():
            self.form_window.lift()
            return
            
        title = "Edit Customer" if edit_mode else "Add New Customer" # Renamed
        self.form_window = tk.Toplevel(self)
        self.form_window.title(title)
        self.form_window.transient(self)
        self.form_window.grab_set()
        
        form_frame = ttk.Frame(self.form_window, padding=self.app.get_scaled_size(20))
        form_frame.pack(fill="both", expand=True)

        fields = ['name', 'phone', 'address', 'email', 'loyalty_points']
        entries = {}
        
        entry_font = self.app.get_scaled_font(10)
        label_font = self.app.get_scaled_font(10)
        
        for i, field in enumerate(fields):
            label_text = f"{field.replace('_',' ').title()}:"
            ttk.Label(form_frame, text=label_text, font=label_font).grid(row=i, column=0, padx=self.app.get_scaled_size(10), pady=self.app.get_scaled_size(8), sticky='w')
            entry = ttk.Entry(form_frame, width=40, font=entry_font)
            
            if initial_data:
                value = initial_data.get(field)
                if value is not None:
                    entry.insert(0, value)

            entry.grid(row=i, column=1, padx=self.app.get_scaled_size(10), pady=self.app.get_scaled_size(8))
            entries[field] = entry
        
        entries['name'].focus_set()
        
        button_frame = ttk.Frame(form_frame)
        button_frame.grid(row=len(fields), columnspan=2, pady=self.app.get_scaled_size(20))
        
        item_id = initial_data.get('id') if initial_data else None
        save_cmd = lambda: self.save_customer(entries, self.form_window, item_id=item_id)
        
        # --- MODIFIED: Save Button Text ---
        ttk.Button(button_frame, text="Save Customer", command=save_cmd, style="success.TButton").pack(side=tk.LEFT, padx=self.app.get_scaled_size(5))
        ttk.Button(button_frame, text="Cancel", command=self.form_window.destroy, style="secondary.TButton").pack(side=tk.LEFT, padx=self.app.get_scaled_size(5))

    def open_customer_form_edit(self, customer_data):
        # Include created_at if it exists in the data tuple
        fields = ['id', 'name', 'phone', 'email', 'address', 'loyalty_points']
        if len(customer_data) > 6:
            fields.append('created_at')
        initial_data = dict(zip(fields, customer_data))
        self.open_customer_form(edit_mode=True, initial_data=initial_data)

    def save_customer(self, entries, win, item_id=None):
        vals = {f: e.get() for f, e in entries.items()}
        if not all([vals['name'], vals['phone']]): 
            messagebox.showerror("Error", "Name and Phone are required.", parent=win)
            return
        try:
            loyalty_points_val = int(vals['loyalty_points'] or 0)
            if item_id: # Editing existing customer
                sql = "UPDATE customers SET name=?, phone=?, address=?, email=?, loyalty_points=? WHERE id=?"
                params = (vals['name'], vals['phone'], vals['address'], vals['email'], loyalty_points_val, item_id)
            else: # Adding new customer
                # --- MODIFIED: Insert with current timestamp for created_at ---
                sql = "INSERT INTO customers (name, phone, address, email, loyalty_points, created_at) VALUES (?, ?, ?, ?, ?, ?)"
                current_time = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                params = (vals['name'], vals['phone'], vals['address'], vals['email'], loyalty_points_val, current_time)
                
            database.execute_sql(self.db_conn, sql, params)
            messagebox.showinfo("Success", "Customer saved.", parent=win) # Renamed
            win.destroy()
            self.filter_customers()
        except sqlite3.IntegrityError: 
            messagebox.showerror("Error", "A customer with this phone number already exists.", parent=win) # Renamed
        except ValueError: 
            messagebox.showerror("Error", "Loyalty points must be a whole number.", parent=win)
        except Exception as e: 
            messagebox.showerror("Error", f"An error occurred: {e}", parent=win)

    def view_customer_history(self, customer_data):
        customer_id, customer_name = customer_data[0], customer_data[1]
        win = tk.Toplevel(self)
        win.title(f"Purchase History for {customer_name}")
        win.geometry(f"{self.app.get_scaled_size(800)}x{self.app.get_scaled_size(500)}")
        win.transient(self)
        win.grab_set()

        style = ttk.Style(win)
        style.configure("Treeview", rowheight=self.app.get_scaled_size(25), font=self.app.get_scaled_font(9))
        style.configure("Treeview.Heading", font=self.app.get_scaled_font(10, "bold"))
        
        cols = ('sale_id', 'date', 'total', 'payment_method', 'status')
        history_tree = ttk.Treeview(win, columns=cols, show='headings')
        for col in cols: 
            history_tree.heading(col, text=col.replace('_',' ').title())
            # Adjust column widths
            width = 150
            if col == 'sale_id': width = 50
            elif col == 'date': width = 150
            elif col == 'total': width = 100
            history_tree.column(col, width=self.app.get_scaled_size(width), anchor='center')

        history_tree.pack(fill=tk.BOTH, expand=True, padx=self.app.get_scaled_size(10), pady=self.app.get_scaled_size(10))
        
        sales = database.execute_sql(self.db_conn, "SELECT id, strftime('%Y-%m-%d %H:%M', sale_date), final_amount, payment_method, status FROM sales WHERE customer_id = ? ORDER BY sale_date DESC", (customer_id,), fetch='all')
        if sales:
            currency = self.app.settings.get('currency_symbol', 'Rs.')
            for sale in sales: 
                # Format the total amount with currency
                formatted_sale = list(sale)
                formatted_sale[2] = f"{currency} {sale[2]:,.2f}"
                history_tree.insert("", tk.END, values=formatted_sale)

    def view_selected_customer_history(self):
        selected_ids = [cid for cid, var in self.selected_customers.items() if var.get()]
        if not selected_ids or len(selected_ids) > 1: return
        
        customer_id = selected_ids[0]
        # Fetch all necessary data for the function
        customer_data = database.execute_sql(self.db_conn, "SELECT id, name, phone, email, address, loyalty_points FROM customers WHERE id = ?", (customer_id,), fetch='one')
        if customer_data:
            self.view_customer_history(customer_data)
        
    def cleanup_popups(self):
        if self.form_window and self.form_window.winfo_exists():
            self.form_window.destroy()
            self.form_window = None