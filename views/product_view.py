# views/product_view.py

import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog
import database, os, pandas as pd, sqlite3
from ttkbootstrap.scrolled import ScrolledText # <-- FIX 1: Added the missing import

class ProductView(ttk.Frame):
    def __init__(self, parent, app_instance):
        super().__init__(parent, padding=(20, 10))
        self.parent = parent
        self.app = app_instance
        self.db_conn = self.app.db_conn
        self.parent.add(self, text="Services & Products") 
        self.card_widgets = []
        self._after_id = None
        self.selected_products = {}
        self.form_window = None

        self.product_search_var = tk.StringVar()
        self.category_filter_var = tk.StringVar(value="All Categories")
        self.discount_filter_var = tk.StringVar(value="All Products")

        self.rowconfigure(1, weight=1)
        self.columnconfigure(0, weight=1)

        controls_frame = ttk.Frame(self)
        controls_frame.grid(row=0, column=0, sticky="ew", pady=(0, 15))
        controls_frame.columnconfigure(1, weight=1)

        ttk.Label(controls_frame, text="OmniPOS Inventory & Service Catalog", font=("Helvetica", 22, "bold")).grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 10))

        actions_row_frame = ttk.Frame(controls_frame)
        actions_row_frame.grid(row=1, column=0, columnspan=3, sticky="ew")
        actions_row_frame.columnconfigure(1, weight=1)

        filter_frame = ttk.LabelFrame(actions_row_frame, text="Filters")
        filter_frame.grid(row=0, column=0, sticky="w", padx=(0,10))
        
        ttk.Label(filter_frame, text="Category:").pack(side=tk.LEFT, padx=(10,5), pady=10)
        self.category_filter_combo = ttk.Combobox(filter_frame, textvariable=self.category_filter_var, state="readonly", width=20)
        self.category_filter_combo.pack(side=tk.LEFT, padx=(0,10), pady=10)
        self.category_filter_combo.bind("<<ComboboxSelected>>", self.filter_products)

        ttk.Label(filter_frame, text="Show:").pack(side=tk.LEFT, padx=(10,5), pady=10)
        self.discount_filter_combo = ttk.Combobox(filter_frame, textvariable=self.discount_filter_var, state="readonly", width=15, values=["All Products", "Discounted Only"])
        self.discount_filter_combo.pack(side=tk.LEFT, padx=(0,10), pady=10)
        self.discount_filter_combo.bind("<<ComboboxSelected>>", self.filter_products)
        ttk.Button(filter_frame, text="Reset", command=self.reset_filters, style="secondary.TButton").pack(side=tk.LEFT, padx=10, pady=10)

        search_frame = ttk.LabelFrame(actions_row_frame, text="Search by Name or Code") 
        search_frame.grid(row=0, column=1, sticky="ew")
        self.product_search_var.trace_add("write", lambda *args: self.filter_products())
        search_entry = ttk.Entry(search_frame, textvariable=self.product_search_var, font=("Helvetica", 12))
        search_entry.pack(padx=10, pady=10, ipady=2, fill='x', expand=True)
        
        actions_container_frame = ttk.Frame(actions_row_frame)
        actions_container_frame.grid(row=0, column=2, sticky="e")

        discount_frame = ttk.Labelframe(actions_container_frame, text="Store-Wide Discount")
        discount_frame.pack(side=tk.LEFT, padx=(0, 10), fill="y")
        self.global_discount_entry = ttk.Entry(discount_frame, width=5)
        self.global_discount_entry.pack(side=tk.LEFT, padx=(5,0), pady=10)
        try:
            global_discount_setting = float(self.app.settings.get('global_discount_percent', 0.0)) * 100
            self.global_discount_entry.insert(0, int(global_discount_setting))
        except (ValueError, TypeError):
             self.global_discount_entry.insert(0, 0)

        ttk.Label(discount_frame, text="%").pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(discount_frame, text="Set", command=self.set_global_discount, style="secondary-outline").pack(side=tk.LEFT, padx=(0,5), pady=10)

        actions_frame = ttk.LabelFrame(actions_container_frame, text="Actions")
        actions_frame.pack(side=tk.LEFT, fill='y')
        self.set_discount_btn = ttk.Button(actions_frame, text="Set Discount", command=self.set_discount_for_selected, style="warning.TButton", state="disabled")
        self.set_discount_btn.pack(side=tk.LEFT, padx=5, pady=10, ipady=2)
        self.delete_selected_btn = ttk.Button(actions_frame, text="Delete Selected", command=self.delete_selected_products, style="danger.TButton", state="disabled")
        self.delete_selected_btn.pack(side=tk.LEFT, padx=5, pady=10, ipady=2)
        ttk.Button(actions_frame, text="Import from Excel", command=self.open_import_window, style="info.TButton").pack(side=tk.LEFT, padx=5, pady=10, ipady=2)
        ttk.Button(actions_frame, text="Add New Service / Item", command=self.open_product_form, style="success.TButton").pack(side=tk.LEFT, padx=5, pady=10, ipady=2)
        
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
        
        self.load_categories()
        self.filter_products()
        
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

    def _create_product_card(self, parent, product_data):
        # --- MODIFIED: Unpack new data structure ---
        p_id, sku, name, category, price_per_item, cost_per_item, stock, discount_percent, pra_tax_percent, sales_tax_percent, image_path = product_data
        
        card = ttk.Frame(parent, style="primary.TFrame", padding=10, relief="solid", borderwidth=1)
        card.columnconfigure(1, weight=1)
        
        self.selected_products[p_id] = tk.BooleanVar()
        chk = ttk.Checkbutton(card, variable=self.selected_products[p_id], style="primary.TCheckbutton", command=self._update_bulk_buttons_state)
        chk.grid(row=0, column=0, sticky="nw", padx=(0,5))
        
        name_label = ttk.Label(card, text=name or "N/A", font=("Helvetica", 12, "bold"), style="inverse-primary.TLabel", wraplength=250)
        name_label.grid(row=0, column=1, sticky="w", pady=(0, 5))
        
        details_frame = ttk.Frame(card, style="primary.TFrame")
        details_frame.grid(row=1, column=0, columnspan=2, sticky="ew", padx=(5,0))
        details_frame.columnconfigure(1, weight=1)
        details_frame.columnconfigure(3, weight=1)

        ttk.Label(details_frame, text="ID:", font=("Helvetica", 9, "bold"), style="inverse-primary.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(details_frame, text=p_id, style="inverse-primary.TLabel").grid(row=0, column=1, sticky="w", padx=5)
        ttk.Label(details_frame, text="Code:", font=("Helvetica", 9, "bold"), style="inverse-primary.TLabel").grid(row=1, column=0, sticky="w")
        ttk.Label(details_frame, text=sku, style="inverse-primary.TLabel").grid(row=1, column=1, sticky="w", padx=5)
        ttk.Label(details_frame, text="Category:", font=("Helvetica", 9, "bold"), style="inverse-primary.TLabel").grid(row=2, column=0, sticky="w")
        ttk.Label(details_frame, text=category or "N/A", style="inverse-primary.TLabel").grid(row=2, column=1, sticky="w", padx=5)
        
        ttk.Label(details_frame, text="Price:", font=("Helvetica", 9, "bold"), style="inverse-primary.TLabel").grid(row=0, column=2, sticky="w", padx=(10, 0))
        ttk.Label(details_frame, text=f"{self.app.settings.get('currency_symbol', 'Rs.')} {price_per_item:.2f}", style="inverse-primary.TLabel").grid(row=0, column=3, sticky="w", padx=5)
        ttk.Label(details_frame, text="Cost:", font=("Helvetica", 9, "bold"), style="inverse-primary.TLabel").grid(row=1, column=2, sticky="w", padx=(10, 0))
        ttk.Label(details_frame, text=f"{self.app.settings.get('currency_symbol', 'Rs.')} {cost_per_item:.2f}", style="inverse-primary.TLabel").grid(row=1, column=3, sticky="w", padx=5)
        
        stock_display = "N/A (Service)" if stock is None else f"{int(stock)} units/kits"
        ttk.Label(details_frame, text="Stock:", font=("Helvetica", 9, "bold"), style="inverse-primary.TLabel").grid(row=2, column=2, sticky="w", padx=(10, 0))
        ttk.Label(details_frame, text=stock_display, style="inverse-primary.TLabel").grid(row=2, column=3, sticky="w", padx=5)
        
        # --- MODIFIED: Show new taxes ---
        ttk.Label(details_frame, text="PRA Tax:", font=("Helvetica", 9, "bold"), style="inverse-primary.TLabel").grid(row=3, column=2, sticky="w", padx=(10,0))
        ttk.Label(details_frame, text=f"{pra_tax_percent:.2f}%", style="inverse-primary.TLabel").grid(row=3, column=3, sticky="w", padx=5)
        ttk.Label(details_frame, text="Sales Tax:", font=("Helvetica", 9, "bold"), style="inverse-primary.TLabel").grid(row=4, column=2, sticky="w", padx=(10,0))
        ttk.Label(details_frame, text=f"{sales_tax_percent:.2f}%", style="inverse-primary.TLabel").grid(row=4, column=3, sticky="w", padx=5)

        if discount_percent > 0:
            discount_label = ttk.Label(details_frame, text=f"{discount_percent * 100:.0f}% OFF", style="danger-inverse.TLabel", font=("Helvetica", 9, "bold"))
            discount_label.grid(row=5, column=0, columnspan=4, sticky="w", pady=(5,0))

        button_frame = ttk.Frame(card, style="primary.TFrame")
        button_frame.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        button_frame.columnconfigure((0, 1), weight=1)
        
        edit_cmd = lambda data=product_data: self.open_product_form_edit(data)
        delete_cmd = lambda p_id=p_id: self.delete_single_product(p_id)
        
        ttk.Button(button_frame, text="Edit", command=edit_cmd, style="warning.TButton").grid(row=0, column=0, sticky="ew", padx=(0, 2))
        ttk.Button(button_frame, text="Delete", command=delete_cmd, style="danger.TButton").grid(row=0, column=1, sticky="ew", padx=(2, 0))
        
        self.bind_mousewheel(card)
        return card

    def _reflow_cards(self):
        canvas_width = self.canvas.winfo_width()
        card_width, padding = 320, 15
        num_columns = max(1, canvas_width // (card_width + padding))

        for i, card in enumerate(self.card_widgets):
            row, col = divmod(i, num_columns)
            card.grid(row=row, column=col, padx=5, pady=5, sticky="nsew")

        for c in range(num_columns):
            self.card_container.columnconfigure(c, weight=1, minsize=card_width - padding)
        
        self.card_container.update_idletasks()
        self.canvas.config(scrollregion=self.canvas.bbox("all"))

    def load_categories(self):
        categories = database.execute_sql(self.db_conn, "SELECT DISTINCT category FROM products WHERE category IS NOT NULL AND category != '' ORDER BY category", fetch='all')
        category_list = ["All Categories"] + [cat[0] for cat in categories]
        self.category_filter_combo['values'] = category_list

    def filter_products(self, event=None):
        for widget in self.card_widgets: widget.destroy()
        self.card_widgets.clear()
        self.selected_products.clear()

        search_term = self.product_search_var.get()
        category = self.category_filter_var.get()
        discount_filter = self.discount_filter_var.get()
        
        # --- MODIFIED: Select new tax columns ---
        base_query = "SELECT id, sku, name, category, price_per_meter, cost_per_meter, stock_quantity, discount_percent, pra_tax_percent, sales_tax_percent, image_path FROM products"
        conditions = []
        params = []

        if search_term:
            conditions.append("(name LIKE ? OR sku LIKE ?)")
            params.extend([f'%{search_term}%', f'%{search_term}%'])
        
        if category and category != "All Categories":
            conditions.append("category = ?")
            params.append(category)
        
        if discount_filter == "Discounted Only":
            conditions.append("discount_percent > 0")

        if conditions:
            query = f"{base_query} WHERE {' AND '.join(conditions)} ORDER BY name"
        else:
            query = f"{base_query} ORDER BY name"

        products = database.execute_sql(self.db_conn, query, tuple(params), fetch='all')
        
        if products:
            for product in products:
                card = self._create_product_card(self.card_container, product)
                self.card_widgets.append(card)
        
        self._reflow_cards()
        self._update_bulk_buttons_state()

    def reset_filters(self):
        self.product_search_var.set("")
        self.category_filter_var.set("All Categories")
        self.discount_filter_var.set("All Products")
        self.filter_products()

    def _update_bulk_buttons_state(self):
        selected_count = sum(var.get() for var in self.selected_products.values())
        state = "normal" if selected_count > 0 else "disabled"
        self.delete_selected_btn.config(state=state)
        self.set_discount_btn.config(state=state)

    def delete_selected_products(self):
        ids_to_delete = [pid for pid, var in self.selected_products.items() if var.get()]
        if not ids_to_delete:
            messagebox.showwarning("No Selection", "Please select items using the checkboxes to delete.")
            return

        if messagebox.askyesno("Confirm Deletion", f"Are you sure you want to permanently delete {len(ids_to_delete)} selected service(s)/item(s)?"):
            try:
                placeholders = ', '.join('?' for _ in ids_to_delete)
                database.execute_sql(self.db_conn, f"DELETE FROM products WHERE id IN ({placeholders})", ids_to_delete)
                self.filter_products()
                self.load_categories()
                messagebox.showinfo("Success", f"{len(ids_to_delete)} item(s) deleted.")
            except Exception as e:
                messagebox.showerror("Error", f"An error occurred during deletion: {e}")

    def set_discount_for_selected(self):
        ids_to_update = [pid for pid, var in self.selected_products.items() if var.get()]
        if not ids_to_update:
            messagebox.showwarning("No Selection", "Please select items to apply a discount.")
            return

        discount = simpledialog.askinteger("Set Discount", "Enter discount percentage (e.g., 15 for 15%):", parent=self, minvalue=0, maxvalue=100)
        
        if discount is not None:
            try:
                discount_float = float(discount) / 100.0
                placeholders = ', '.join('?' for _ in ids_to_update)
                params = [discount_float] + ids_to_update
                database.execute_sql(self.db_conn, f"UPDATE products SET discount_percent = ? WHERE id IN ({placeholders})", params)
                self.filter_products()
                messagebox.showinfo("Success", f"Discount of {discount}% applied to {len(ids_to_update)} item(s).")
            except Exception as e:
                messagebox.showerror("Error", f"An error occurred: {e}")

    def delete_single_product(self, product_id):
        product_info = database.execute_sql(self.db_conn, "SELECT name FROM products WHERE id = ?", (product_id,), fetch='one')
        product_name = product_info[0] if product_info else "the selected item"

        if messagebox.askyesno("Confirm Deletion", f"Are you sure you want to permanently delete '{product_name}'?"):
            try:
                database.execute_sql(self.db_conn, "DELETE FROM products WHERE id = ?", (product_id,))
                self.filter_products()
                self.load_categories()
            except Exception as e:
                messagebox.showerror("Error", f"An error occurred during deletion: {e}")

    # --- MODIFIED: Add/Edit Form for new taxes ---
    def open_product_form(self, edit_mode=False, initial_data=None):
        title = "Edit Service / Item" if edit_mode else "Add New Service / Item"
        self.form_window = tk.Toplevel(self); self.form_window.title(title); self.form_window.transient(self); self.form_window.grab_set(); self.form_window.geometry("450x400") 
        
        # --- MODIFIED: fields list with new tax columns ---
        fields = ['sku', 'name', 'category', 'price_per_meter', 'cost_per_meter', 'stock_quantity', 'pra_tax_percent', 'sales_tax_percent']
        entries = {}
        
        form_frame = ttk.Frame(self.form_window, padding=15)
        form_frame.pack(fill="both", expand=True)

        for i, field in enumerate(fields):
            if field == 'sku': label_text = "Service/Product Code"
            elif field == 'name': label_text = "Service/Product Name"
            elif field == 'price_per_meter': label_text = "Price Per Service/Item (Rs.)"
            elif field == 'cost_per_meter': label_text = "Supplier/Material Cost (Rs.)"
            elif field == 'stock_quantity': label_text = "Stock Quantity (Units/Kits)"
            # --- MODIFIED: New tax labels ---
            elif field == 'pra_tax_percent': label_text = "PRA Tax (%)"
            elif field == 'sales_tax_percent': label_text = "Sales Tax (%)"
            else: label_text = field.replace('_', ' ').title()

            ttk.Label(form_frame, text=f"{label_text}:").grid(row=i, column=0, padx=10, pady=5, sticky='w')
            
            if field == 'category':
                category_var = tk.StringVar()
                if initial_data and 'category' in initial_data:
                    category_var.set(initial_data['category'])
                
                category_combo = ttk.Combobox(form_frame, textvariable=category_var, width=28)
                
                categories = database.execute_sql(self.db_conn, "SELECT DISTINCT category FROM products WHERE category IS NOT NULL AND category != '' ORDER BY category", fetch='all')
                category_list = [cat[0] for cat in categories]
                category_combo['values'] = category_list
                
                def filter_categories(*args):
                    typed = category_var.get().lower()
                    if typed == '':
                        category_combo['values'] = category_list
                    else:
                        filtered = [cat for cat in category_list if typed in cat.lower()]
                        category_combo['values'] = filtered
                
                category_var.trace('w', filter_categories)
                category_combo.bind('<KeyRelease>', filter_categories)
                
                category_combo.grid(row=i, column=1, padx=10, pady=5, sticky='ew')
                entries[field] = category_combo
            else:
                entry = ttk.Entry(form_frame, width=30)
                if initial_data:
                    value = initial_data.get(field, '')
                    # Handle stock_quantity formatting
                    if field == 'stock_quantity':
                        if value is None:
                            entry.insert(0, "") # Show empty for services (NULL stock)
                        elif isinstance(value, (int, float)) and value == int(value):
                            entry.insert(0, int(value))
                        else:
                            entry.insert(0, value)
                    else:
                         entry.insert(0, value)
                entry.grid(row=i, column=1, padx=10, pady=5, sticky='ew')
                entries[field] = entry
        
        form_frame.columnconfigure(1, weight=1)
        save_cmd = lambda: self.save_product(entries, self.form_window, item_id=initial_data.get('id') if initial_data else None)
        ttk.Button(form_frame, text="Save Service / Item", command=save_cmd, style="success").grid(row=len(fields), columnspan=2, pady=20)

    def open_product_form_edit(self, product_data=None):
        if not product_data: return
        # --- MODIFIED: fields list for editing ---
        fields = ['id', 'sku', 'name', 'category', 'price_per_meter', 'cost_per_meter', 'stock_quantity', 'discount_percent', 'pra_tax_percent', 'sales_tax_percent', 'image_path']
        initial_data = dict(zip(fields, product_data))
        self.open_product_form(edit_mode=True, initial_data=initial_data)

    # --- MODIFIED: Save function for new taxes ---
    def save_product(self, entries, win, item_id=None):
        values = {field: entry.get() for field, entry in entries.items()}
        try:
            # Stock is no longer required (can be NULL for services)
            if not all([values['sku'], values['name'], values['price_per_meter'], values['cost_per_meter']]):
                messagebox.showerror("Error", "Code, Name, Price, and Cost fields are required.", parent=win); return
            
            price_val = float(values['price_per_meter'])
            cost_price_val = float(values['cost_per_meter'])
            
            # Handle stock: if empty, save as NULL (for services)
            stock_val_str = values['stock_quantity'].strip()
            stock_val = float(stock_val_str) if stock_val_str else None 
            
            pra_tax_val = float(values.get('pra_tax_percent') or 0.0)
            sales_tax_val = float(values.get('sales_tax_percent') or 0.0)

            if item_id:
                sql = "UPDATE products SET sku=?, name=?, category=?, price_per_meter=?, cost_per_meter=?, stock_quantity=?, pra_tax_percent=?, sales_tax_percent=? WHERE id=?"
                params = (str(values['sku']), values['name'], values['category'], price_val, cost_price_val, stock_val, pra_tax_val, sales_tax_val, item_id)
            else:
                sql = "INSERT INTO products (sku, name, category, price_per_meter, cost_per_meter, stock_quantity, pra_tax_percent, sales_tax_percent) VALUES (?, ?, ?, ?, ?, ?, ?, ?)"
                params = (str(values['sku']), values['name'], values['category'], price_val, cost_price_val, stock_val, pra_tax_val, sales_tax_val)
            
            database.execute_sql(self.db_conn, sql, params)
            messagebox.showinfo("Success", f"Service/Item {'updated' if item_id else 'added'}.", parent=win); win.destroy(); self.filter_products()
        except sqlite3.IntegrityError:
            messagebox.showerror("Error", "An item with this Code already exists.", parent=win)
        except ValueError:
            messagebox.showerror("Invalid Input", "Price, Cost, Stock, and Tax fields must be valid numbers.", parent=win)
        except Exception as e: 
            messagebox.showerror("Error", f"An error occurred: {e}", parent=win)
    
    def cleanup_popups(self):
        if self.form_window and self.form_window.winfo_exists():
            self.form_window.destroy()
            self.form_window = None
            
    def set_global_discount(self):
        try:
            discount_val = float(self.global_discount_entry.get())
            if 0 <= discount_val <= 100:
                discount_fraction = discount_val / 100.0
                database.execute_sql(self.db_conn, "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", ('global_discount_percent', discount_fraction))
                self.app.load_settings()
                database.execute_sql(self.db_conn, "UPDATE products SET discount_percent = ?", (discount_fraction,))
                self.filter_products()
                messagebox.showinfo("Success", f"Store-wide discount of {discount_val}% applied to all items.")
            else: 
                messagebox.showerror("Error", "Discount must be between 0 and 100.")
        except ValueError: 
            messagebox.showerror("Error", "Please enter a valid number for the discount.")

    # --- MODIFIED: Import Window Instructions ---
    def open_import_window(self):
        self.form_window = tk.Toplevel(self); self.form_window.title("Import Services/Items from File"); self.form_window.geometry("600x450"); self.form_window.transient(self); self.form_window.grab_set()
        
        instructions_text = """
        **Strict Rules for Excel (.xlsx) or CSV (.csv) File:**

        1.  **Columns MUST be named EXACTLY (lowercase):**
            * `code` (Required, UNIQUE text/number, e.g., SVC-001)
            * `name` (Required, text, e.g., Glow Facial)
            * `price` (Required, NUMBER only, e.g., 1500)
            * `cost` (Required, NUMBER only, e.g., 500)
            * `stock_units` (Required, WHOLE NUMBER or leave BLANK for services)
            * `category` (Optional, text, e.g., Facial)
            * `pra_tax_percent` (Optional, NUMBER only, e.g., 5 for 5%)
            * `sales_tax_percent` (Optional, NUMBER only, e.g., 16 for 16%)

        2.  **Required fields (code, name, price, cost) cannot be empty.**
        3.  **Code** must be unique for each service/item.
        4.  **Price, Cost, Taxes** must contain only numbers.
        5.  **Stock Units** must be a whole number (0, 1, 10, etc.) or BLANK/NULL for services.
        6.  **Do NOT include** currency symbols (like Rs.) or % signs in the file.
        7.  **Remove any extra sheets, rows, or columns** not part of the data.

        **Failure to follow these rules may cause the import to fail or import incorrect data.**
        """
        instruction_frame = ttk.Labelframe(self.form_window, text="File Format Instructions", padding=15); instruction_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        instr_text_widget = ScrolledText(instruction_frame, height=15, width=70, wrap=tk.WORD, autohide=True)
        instr_text_widget.pack(fill="both", expand=True)
        instr_text_widget.insert('1.0', instructions_text)
        # --- FIX 2: Correct way to disable ScrolledText ---
        instr_text_widget.text.configure(state="disabled") 
        
        ttk.Button(self.form_window, text="Select File and Import", command=lambda: self.import_products_from_file(self.form_window), style="success").pack(pady=15, ipady=10)

    # --- MODIFIED: Import Logic for new taxes ---
    def import_products_from_file(self, parent_window):
        file_path = filedialog.askopenfilename(title="Select Excel or CSV file", filetypes=[("Excel/CSV", "*.xlsx *.csv")], parent=parent_window)
        if not file_path: return
        try:
            df = pd.read_csv(file_path, dtype={'code': str}) if file_path.endswith('.csv') else pd.read_excel(file_path, dtype={'code': str})
            df.columns = [x.lower().strip().replace(" ", "_") for x in df.columns]
            
            required_cols = ['code', 'name', 'price', 'cost'] # stock_units is recommended but not strictly required
            missing_cols = [col for col in required_cols if col not in df.columns]
            if missing_cols:
                 messagebox.showerror("Import Error", f"Missing required column(s): {', '.join(missing_cols)}", parent=parent_window)
                 return

            imported_count = 0
            skipped_rows = []
            for index, row in df.iterrows():
                try:
                    sku_val = str(row.get('code', '')).strip()
                    name_val = str(row.get('name', '')).strip()
                    
                    if not sku_val or not name_val or pd.isna(row.get('price')) or pd.isna(row.get('cost')):
                        skipped_rows.append(index + 2)
                        continue
                        
                    price_val = float(row['price'])
                    cost_price_val = float(row['cost'])
                    
                    # Handle stock: if 'stock_units' column is missing, or value is blank/NaN, set as None (service)
                    if 'stock_units' not in row or pd.isna(row['stock_units']):
                        stock_val = None
                    else:
                        stock_val = int(row['stock_units'])
                        if stock_val < 0:
                            skipped_rows.append(index + 2)
                            continue
                            
                    pra_tax_val = float(row.get('pra_tax_percent', 0.0) or 0.0)
                    sales_tax_val = float(row.get('sales_tax_percent', 0.0) or 0.0)

                    sql = """
                        INSERT INTO products (sku, name, category, price_per_meter, cost_per_meter, stock_quantity, pra_tax_percent, sales_tax_percent, discount_percent) 
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0) 
                        ON CONFLICT(sku) DO UPDATE SET 
                            name=excluded.name, category=excluded.category, price_per_meter=excluded.price_per_meter, 
                            cost_per_meter=excluded.cost_per_meter, stock_quantity=excluded.stock_quantity, 
                            pra_tax_percent=excluded.pra_tax_percent, sales_tax_percent=excluded.sales_tax_percent;
                    """
                    params = (
                        sku_val, 
                        name_val, 
                        str(row.get('category', '')).strip(), 
                        price_val, 
                        cost_price_val, 
                        stock_val,
                        pra_tax_val,
                        sales_tax_val
                    )
                    database.execute_sql(self.db_conn, sql, params)
                    imported_count += 1
                except (ValueError, TypeError) as ve:
                    print(f"Skipping row {index+2}: Invalid number format - {ve}")
                    skipped_rows.append(index + 2)
                except sqlite3.IntegrityError:
                     print(f"Skipping row {index+2}: Code '{sku_val}' likely already exists.")
                     skipped_rows.append(index + 2)
                except Exception as e:
                    print(f"Skipping row {index+2}: Unexpected error - {e}")
            
            info_message = f"{imported_count} services/items successfully imported/updated."
            if skipped_rows:
                info_message += f"\n\nSkipped rows due to errors or missing data: {', '.join(map(str, skipped_rows[:10]))}{'...' if len(skipped_rows) > 10 else ''}"
            messagebox.showinfo("Import Complete", info_message, parent=parent_window)
            
            parent_window.destroy(); self.load_categories(); self.filter_products()
        except Exception as e:
            messagebox.showerror("Import Error", f"An error occurred during the import process: {e}", parent=parent_window)