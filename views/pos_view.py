# views/pos_view.py
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import database
import invoice_generator
import os
import webbrowser
import printer 
import time
import datetime # <-- This import is correct

class POSView(ttk.Frame):
    def __init__(self, parent, app_instance):
        super().__init__(parent, padding=app_instance.get_scaled_size(15))
        self.parent = parent
        self.app = app_instance
        self.db_conn = self.app.db_conn
        
        self.cart = {}
        self.all_customers = []
        self.search_popup = None
        self.search_results = []

        self.manual_discount_amount = 0.0
        ### --- MODIFIED: Replaced single manual tax with two --- ###
        self.manual_pra_tax_amount = 0.0
        self.manual_sales_tax_amount = 0.0
        
        self.parent.add(self, text="Service Terminal") 
        
        self.configure_styles()
        self._create_modern_widgets()
        self.clear_sale()

    def configure_styles(self):
        style = ttk.Style()
        style.configure("Header.TLabel", font=self.app.get_scaled_font(20, "bold"))
        style.configure("Subheader.TLabel", font=self.app.get_scaled_font(11, "bold"))
        style.configure("Total.TLabel", font=self.app.get_scaled_font(18, "bold"))
        padding_val = self.app.get_scaled_size(8)
        style.configure("Modern.TButton", padding=(padding_val, padding_val))

    def _create_modern_widgets(self):
        self.columnconfigure(0, weight=3)
        self.columnconfigure(1, weight=2)
        self.rowconfigure(1, weight=1)
        self._create_modern_header()
        self._create_left_panel()
        self._create_right_panel()

    def _create_modern_header(self):
        padding = self.app.get_scaled_size(15)
        header_frame = ttk.Frame(self, style="Card.TFrame", padding=(padding, padding))
        header_frame.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 20))
        header_frame.columnconfigure(1, weight=1)
        logo_size = self.app.get_scaled_size(60)
        logo_frame = ttk.Frame(header_frame, width=logo_size, height=logo_size, style="primary.TFrame")
        logo_frame.grid(row=0, column=0, padx=(0, 20))
        logo_frame.grid_propagate(False)
        try:
            logo_img = Image.open("assets/logo.webp").resize((logo_size, logo_size), Image.LANCZOS)
            self.logo_photo_header = ImageTk.PhotoImage(logo_img)
            ttk.Label(logo_frame, image=self.logo_photo_header, style="inverse-primary.TLabel").place(relx=0.5, rely=0.5, anchor="center")
        except Exception as e:
            print(f"Header logo error: {e}")
            ttk.Label(logo_frame, text="OMNI", font=self.app.get_scaled_font(14, "bold"), 
                      style="inverse-primary.TLabel").place(relx=0.5, rely=0.5, anchor="center")
        title_frame = ttk.Frame(header_frame)
        title_frame.grid(row=0, column=1, sticky="w")
        ttk.Label(title_frame, text="Service Terminal", 
                  style="Header.TLabel").pack(anchor="w")
        ttk.Label(title_frame, text="Omni Software Suite - POS Enterprise Edition", 
                  font=self.app.get_scaled_font(10), foreground="#6c757d").pack(anchor="w")
        action_frame = ttk.Frame(header_frame)
        action_frame.grid(row=0, column=2, sticky="e")
        btn_padding_x = self.app.get_scaled_size(20)
        btn_padding_y = self.app.get_scaled_size(10)
        ttk.Button(action_frame, text="New Billing", command=self.clear_sale, 
                   style="primary.TButton", padding=(btn_padding_x, btn_padding_y)).pack(side="right")

    def _create_left_panel(self):
        left_panel = ttk.Frame(self)
        left_panel.grid(row=1, column=0, sticky="nsew", padx=(0, 15))
        left_panel.rowconfigure(1, weight=1)
        left_panel.columnconfigure(0, weight=1)
        search_card = ttk.LabelFrame(left_panel, text="Service/Product Search", 
                                     padding=20, style="Card.TFrame")
        search_card.grid(row=0, column=0, sticky="ew", pady=(0, 15))
        search_card.columnconfigure(0, weight=1)
        ttk.Label(search_card, text="Search by Service/Product Name or Code", 
                  font=self.app.get_scaled_font(9), foreground="#6c757d").grid(row=0, column=0, sticky="w", pady=(0, 8))
        self.pos_search_entry = ttk.Entry(search_card, font=self.app.get_scaled_font(12))
        self.pos_search_entry.grid(row=1, column=0, sticky="ew", ipady=8)
        self.pos_search_entry.bind('<KeyRelease>', self.on_key_release)
        self.pos_search_entry.bind('<Return>', self.on_search_select)
        self.pos_search_entry.bind('<Down>', self.focus_on_listbox)
        ttk.Label(search_card, text="Press Enter to add, or use arrow keys to navigate results", 
                  font=self.app.get_scaled_font(9), foreground="#6c757d").grid(row=2, column=0, 
                  sticky="w", pady=(8, 0))
        cart_card = ttk.LabelFrame(left_panel, text="Billing Items", 
                                   padding=15, style="Card.TFrame")
        cart_card.grid(row=1, column=0, sticky="nsew")
        cart_card.rowconfigure(0, weight=1)
        cart_card.columnconfigure(0, weight=1)
        cart_container = ttk.Frame(cart_card)
        cart_container.grid(row=0, column=0, sticky="nsew", pady=(0, 15))
        cart_container.rowconfigure(0, weight=1)
        cart_container.columnconfigure(0, weight=1)
        row_height = self.app.get_scaled_size(28)
        ttk.Style().configure("Treeview", rowheight=row_height, font=self.app.get_scaled_font(9))
        ttk.Style().configure("Treeview.Heading", font=self.app.get_scaled_font(10, "bold"))
        
        cols = ("code", "name", "quantity", "price", "discount", "total")
        self.cart_tree = ttk.Treeview(cart_container, columns=cols, show="headings", 
                                      style="primary.Treeview", height=10)
        self.cart_tree.heading('code', text='Code')
        self.cart_tree.heading('name', text='Service / Product')
        self.cart_tree.heading('quantity', text='Quantity')
        self.cart_tree.heading('price', text='Price')
        self.cart_tree.heading('discount', text='Discount')
        self.cart_tree.heading('total', text='Amount')
        
        self.cart_tree.column('code', width=80, anchor=tk.W)
        self.cart_tree.column('name', width=250, anchor=tk.W)
        self.cart_tree.column('quantity', width=80, anchor=tk.CENTER)
        self.cart_tree.column('price', width=100, anchor=tk.E)
        self.cart_tree.column('discount', width=100, anchor=tk.E)
        self.cart_tree.column('total', width=100, anchor=tk.E)
        
        cart_scroll = ttk.Scrollbar(cart_container, orient="vertical", command=self.cart_tree.yview)
        self.cart_tree.configure(yscrollcommand=cart_scroll.set)
        self.cart_tree.grid(row=0, column=0, sticky="nsew")
        cart_scroll.grid(row=0, column=1, sticky="ns")
        
        cart_actions = ttk.Frame(cart_card)
        cart_actions.grid(row=1, column=0, sticky="ew")
        cart_actions.columnconfigure((0, 1, 2), weight=1) 
        btn_padding = 8
        ttk.Button(cart_actions, text="Set Qty / Count", command=self.set_quantity,
                   style="info.TButton", padding=(btn_padding, btn_padding)).grid(row=0, column=0, sticky="ew", padx=(0, 4))
        
        ttk.Button(cart_actions, text="Modify Item", command=self.modify_selected_item,
                   style="warning.TButton", padding=(btn_padding, btn_padding)).grid(row=0, column=1, sticky="ew", padx=(4, 4))
        
        ttk.Button(cart_actions, text="Remove", command=self.remove_selected_items, 
                   style="danger.TButton", padding=(btn_padding, btn_padding)).grid(row=0, column=2, sticky="ew", padx=(4, 0))

    def _create_right_panel(self):
        right_panel = ttk.Frame(self)
        right_panel.grid(row=1, column=1, sticky="nsew")
        right_panel.columnconfigure(0, weight=1)
        right_panel.rowconfigure(3, weight=1)
        
        padding = 15
        
        customer_card = ttk.LabelFrame(right_panel, text="Customer Information", padding=padding, style="Card.TFrame")
        customer_card.grid(row=0, column=0, sticky="ew", pady=(0, 10), padx=5)
        customer_card.columnconfigure(0, weight=1)
        
        customer_frame = ttk.Frame(customer_card)
        customer_frame.grid(row=0, column=0, sticky="ew")
        customer_frame.columnconfigure(0, weight=1)
        self.customer_combobox = ttk.Combobox(customer_frame, font=self.app.get_scaled_font(10), height=8)
        self.customer_combobox.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.customer_combobox.bind("<KeyRelease>", self._filter_customers)
        ttk.Button(customer_frame, text="+ Customer", command=self._add_new_customer_popup, style="success.TButton", width=8).grid(row=0, column=1)
        
        adjustments_card = ttk.Frame(right_panel)
        adjustments_card.grid(row=1, column=0, sticky="ew", pady=(0, 10), padx=5)
        adjustments_card.columnconfigure(0, weight=1)

        ### --- MODIFIED: Store-Wide Settings --- ###
        store_settings_frame = ttk.LabelFrame(adjustments_card, text="Store-Wide Settings", padding=10)
        store_settings_frame.pack(fill="x", expand=True)
        
        ttk.Label(store_settings_frame, text="Discount (%)").pack(anchor="w") 
        self.store_discount_entry = ttk.Entry(store_settings_frame, font=self.app.get_scaled_font(10)) 
        self.store_discount_entry.pack(fill="x", ipady=3, pady=(0,5))
        self.store_discount_entry.bind("<KeyRelease>", self.update_cart_display)

        ttk.Label(store_settings_frame, text="PRA Tax (%)").pack(anchor="w") 
        self.store_pra_tax_entry = ttk.Entry(store_settings_frame, font=self.app.get_scaled_font(10)) 
        self.store_pra_tax_entry.pack(fill="x", ipady=3, pady=(0,5))
        self.store_pra_tax_entry.bind("<KeyRelease>", self.update_cart_display)
        
        ttk.Label(store_settings_frame, text="Sales Tax (%)").pack(anchor="w") 
        self.store_sales_tax_entry = ttk.Entry(store_settings_frame, font=self.app.get_scaled_font(10)) 
        self.store_sales_tax_entry.pack(fill="x", ipady=3, pady=(0,8))
        self.store_sales_tax_entry.bind("<KeyRelease>", self.update_cart_display)
        
        ttk.Button(store_settings_frame, text="Save Settings", command=self.save_store_settings, style="primary.TButton", padding=6).pack(fill="x")
        ### --- END MODIFIED --- ###

        ### --- MODIFIED: Manual Adjustments --- ###
        manual_adj_frame = ttk.LabelFrame(adjustments_card, text="Manual Adjustments", padding=10)
        manual_adj_frame.pack(fill="x", expand=True, pady=(10,0))
        manual_adj_frame.columnconfigure((0,1,2), weight=1) # 3 columns

        btn_padding = 6
        ttk.Button(manual_adj_frame, text="Discount", command=self.apply_manual_discount, style="secondary.TButton", padding=(btn_padding, btn_padding)).grid(row=0, column=0, sticky="ew", padx=(0,5))
        ttk.Button(manual_adj_frame, text="PRA Tax", command=self.apply_manual_pra_tax, style="secondary.TButton", padding=(btn_padding, btn_padding)).grid(row=0, column=1, sticky="ew", padx=(5,5))
        ttk.Button(manual_adj_frame, text="Sales Tax", command=self.apply_manual_sales_tax, style="secondary.TButton", padding=(btn_padding, btn_padding)).grid(row=0, column=2, sticky="ew", padx=(5,0))
        ### --- END MODIFIED --- ###
        
        ### --- MODIFIED: Billing Summary --- ###
        totals_card = ttk.LabelFrame(right_panel, text="Billing Summary", padding=padding, style="Card.TFrame")
        totals_card.grid(row=2, column=0, sticky="ew", padx=5)
        self.subtotal_label = self._create_modern_total_row(totals_card, "Subtotal:", "default")
        self.discount_label = self._create_modern_total_row(totals_card, "Total Discount:", "warning")
        self.pra_tax_label = self._create_modern_total_row(totals_card, "PRA Tax:", "info") # New
        self.sales_tax_label = self._create_modern_total_row(totals_card, "Sales Tax:", "info") # New
        separator = ttk.Separator(totals_card, orient='horizontal')
        separator.pack(fill='x', pady=5)
        self.grand_total_label = self._create_modern_total_row(totals_card, "GRAND TOTAL:", "success", True)
        ### --- END MODIFIED --- ###
        
        payment_card = ttk.LabelFrame(right_panel, text="Payment Processing", padding=padding, style="Card.TFrame")
        payment_card.grid(row=3, column=0, sticky="nsew", pady=(10, 0), padx=5)
        payment_card.columnconfigure(0, weight=1)
        payment_card.rowconfigure(0, weight=1)

        self.change_due_label = self._create_modern_total_row(payment_card, "Change Due:", "info", True) 
        
        complete_frame = ttk.Frame(payment_card)
        complete_frame.pack(side="bottom", fill="x", pady=(15, 0))
        ttk.Button(complete_frame, text="Complete Billing / Print", command=self.open_payment_dialog, style="success.TButton", padding=10).pack(fill="x")

    def _create_modern_total_row(self, parent, label_text, style="default", large=False):
        frame = ttk.Frame(parent)
        frame.pack(fill='x', pady=2)
        frame.columnconfigure(1, weight=1)
        font_size = 14 if large else 10
        font_weight = "bold" if large else "normal"
        ttk.Label(frame, text=label_text, 
                  font=self.app.get_scaled_font(font_size, font_weight)).grid(row=0, column=0, sticky="w")
        amount_label = ttk.Label(frame, text="Rs. 0.00", 
                                 font=self.app.get_scaled_font(font_size, "bold"), 
                                 anchor='e', style=f"{style}.TLabel")
        amount_label.grid(row=0, column=1, sticky="e")
        return amount_label

    def _load_customers(self):
        customers = database.execute_sql(self.db_conn, "SELECT name FROM customers ORDER BY name", fetch='all')
        self.all_customers = [c[0] for c in customers]
        self.customer_combobox['values'] = ["Walk-in Customer"] + self.all_customers

    def _filter_customers(self, event=None):
        typed = self.customer_combobox.get().lower()
        if not typed or typed.startswith("walk-in"):
            filtered_list = ["Walk-in Customer"] + self.all_customers
        else:
            filtered_list = [name for name in self.all_customers if typed in name.lower()]
        self.customer_combobox['values'] = filtered_list
    
    def _add_new_customer_popup(self):
        win = tk.Toplevel(self)
        win.title("Add New Customer")
        win.transient(self)
        win.grab_set()
        win.geometry(f"{self.app.get_scaled_size(400)}x{self.app.get_scaled_size(350)}")
        padding = self.app.get_scaled_size(20)
        form_frame = ttk.Frame(win, padding=padding)
        form_frame.pack(fill="both", expand=True)
        form_frame.columnconfigure(0, weight=1)
        ttk.Label(form_frame, text="Add New Customer", font=self.app.get_scaled_font(14, "bold")).grid(row=0, column=0, pady=(0, 15))
        fields = [("Name *", "name"), ("Phone", "phone"), ("Address", "address")]
        entries = {}
        for i, (label, key) in enumerate(fields):
            ttk.Label(form_frame, text=label, font=self.app.get_scaled_font(10, "bold")).grid(
                row=(i*2)+1, column=0, sticky="w", pady=(10 if i > 0 else 0, 5))
            entry = ttk.Entry(form_frame, font=self.app.get_scaled_font(10))
            entry.grid(row=(i*2)+2, column=0, sticky="ew", pady=(0, 10), ipady=4)
            entries[key] = entry
            if i == 0:
                entry.focus_set()
        def save_customer():
            name = entries['name'].get().strip()
            phone = entries['phone'].get().strip()
            address = entries['address'].get().strip()
            if not name:
                messagebox.showerror("Required Field", "Customer name is required.", parent=win)
                return
            try:
                current_time = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                database.execute_sql(self.db_conn, 
                    "INSERT INTO customers (name, phone, address, created_at) VALUES (?,?,?,?)", 
                    (name, phone, address, current_time))
                messagebox.showinfo("Success", f"Customer '{name}' added successfully!", parent=win)
                win.destroy()
                self._load_customers()
                self.customer_combobox.set(name)
            except Exception as e:
                messagebox.showerror("Error", f"Could not save customer:\n{e}", parent=win)
        button_frame = ttk.Frame(form_frame)
        button_frame.grid(row=len(fields)*2+1, column=0, sticky="e", pady=(15, 0))
        ttk.Button(button_frame, text="Save Customer", command=save_customer,
                   style="success.TButton").pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(button_frame, text="Cancel", command=win.destroy, 
                   style="secondary.TButton").pack(side=tk.LEFT)

    def clear_sale(self):
        self.cart.clear()
        self.pos_search_entry.delete(0, tk.END)
        self._load_customers()
        self.customer_combobox.set("Walk-in Customer")
        
        self.manual_discount_amount = 0.0
        self.manual_pra_tax_amount = 0.0
        self.manual_sales_tax_amount = 0.0
        self.shipping_charges = 0.0
        
        ### --- MODIFIED: Load new tax settings --- ###
        store_discount = self.app.settings.get('store_wide_discount', "0")
        store_pra_tax = self.app.settings.get('store_wide_pra_tax', "0")
        store_sales_tax = self.app.settings.get('store_wide_sales_tax', "0")
        
        self.store_discount_entry.delete(0, tk.END); self.store_discount_entry.insert(0, str(store_discount))
        self.store_pra_tax_entry.delete(0, tk.END); self.store_pra_tax_entry.insert(0, str(store_pra_tax))
        self.store_sales_tax_entry.delete(0, tk.END); self.store_sales_tax_entry.insert(0, str(store_sales_tax))
        
        self.update_cart_display()
        self.pos_search_entry.focus_set()
    
    ### --- MODIFIED: Save new tax settings --- ###
    def save_store_settings(self):
        try:
            discount = self.store_discount_entry.get().strip() or "0"
            pra_tax = self.store_pra_tax_entry.get().strip() or "0"
            sales_tax = self.store_sales_tax_entry.get().strip() or "0"

            float(discount)
            float(pra_tax)
            float(sales_tax)

            database.execute_sql(self.db_conn, "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", ('store_wide_discount', discount))
            database.execute_sql(self.db_conn, "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", ('store_wide_pra_tax', pra_tax))
            database.execute_sql(self.db_conn, "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", ('store_wide_sales_tax', sales_tax))

            self.app.load_settings()

            messagebox.showinfo("Success", "Store-wide settings saved.")
        except ValueError:
            messagebox.showerror("Invalid Input", "Please enter valid numbers.", parent=self)
        except Exception as e:
            messagebox.showerror("Error", f"Could not save settings:\n{e}", parent=self)
    
    def apply_manual_discount(self):
        d = simpledialog.askfloat("Manual Discount", "Enter discount amount (Rs.):", parent=self, minvalue=0)
        if d is not None:
            self.manual_discount_amount = d
            self.update_cart_display()

    ### --- MODIFIED: New functions for manual PRA/Sales tax --- ###
    def apply_manual_pra_tax(self):
        t = simpledialog.askfloat("Manual PRA Tax", "Enter PRA tax amount (Rs.):", parent=self, minvalue=0)
        if t is not None:
            self.manual_pra_tax_amount = t
            self.update_cart_display()

    def apply_manual_sales_tax(self):
        t = simpledialog.askfloat("Manual Sales Tax", "Enter Sales tax amount (Rs.):", parent=self, minvalue=0)
        if t is not None:
            self.manual_sales_tax_amount = t
            self.update_cart_display()
            
    def modify_selected_item(self):
        selected_items = self.cart_tree.selection()
        if not selected_items:
            messagebox.showwarning("Selection Required", "Please select an item to modify.")
            return
        
        item_id = int(selected_items[0])
        item_data = self.cart.get(item_id)

        if item_data:
            dialog = ItemModifyDialog(self, self.app, item_data)
            self.wait_window(dialog)
            if dialog.saved:
                self.cart[item_id] = dialog.updated_item_data
                self.update_cart_display()
                
    def on_key_release(self, event):
        if event.keysym in ("Up", "Down", "Return", "Escape"): return
        search_term = self.pos_search_entry.get()
        if not search_term: self.hide_search_popup(); return
        
        ### --- MODIFIED: SQL query to select new tax columns --- ###
        sql = "SELECT id, sku, name, price_per_meter, stock_quantity, discount_percent, cost_per_meter, pra_tax_percent, sales_tax_percent FROM products WHERE (sku LIKE ? OR name LIKE ?) AND (stock_quantity > 0 OR stock_quantity IS NULL OR stock_quantity = 0) ORDER BY name LIMIT 10"
        self.search_results = database.execute_sql(self.db_conn, sql, (f'%{search_term}%', f'%{search_term}%'), fetch='all')
        if self.search_results: self.show_search_popup(self.search_results)
        else: self.hide_search_popup()

    def show_search_popup(self, results):
        if not self.search_popup or not self.search_popup.winfo_exists():
            self.search_popup = tk.Toplevel(self.app)
            self.search_popup.overrideredirect(True)
            self.search_popup.configure(bg='white', relief='solid', bd=1)
            self.search_listbox = tk.Listbox(self.search_popup, 
                font=self.app.get_scaled_font(10), 
                width=self.app.get_scaled_size(60), height=8,
                relief="flat", borderwidth=0, highlightthickness=0,
                selectbackground='#007bff', selectforeground='white',
                activestyle='none')
            self.search_listbox.pack(fill=tk.BOTH, expand=True, padx=1, pady=1)
            self.search_listbox.bind("<Double-1>", self.on_search_select)
            self.search_listbox.bind("<Return>", self.on_search_select)
            self.search_listbox.bind("<Escape>", lambda e: self.hide_search_popup())
        self.search_listbox.delete(0, tk.END)
        for prod in results:
            stock_val = prod[4]
            stock_display = "Service" if stock_val is None else f"{int(stock_val)} units"
            display_text = f"{prod[2]} (Code: {prod[1]}) - Stock: {stock_display} - Rs.{prod[3]:.2f}"
            self.search_listbox.insert(tk.END, display_text)
        x = self.pos_search_entry.winfo_rootx()
        y = self.pos_search_entry.winfo_rooty() + self.pos_search_entry.winfo_height() + 2
        self.search_popup.geometry(f"+{x}+{y}")
        self.search_popup.deiconify()
    
    def hide_search_popup(self):
        if self.search_popup and self.search_popup.winfo_exists(): self.search_popup.withdraw()
    
    def on_search_select(self, event=None):
        selected_product_data = None
        if self.search_results:
            if not self.search_popup or not self.search_popup.winfo_viewable():
                selected_product_data = self.search_results[0]
            else:
                selection_indices = self.search_listbox.curselection()
                if not selection_indices:
                    selected_product_data = self.search_results[0]
                else:
                    selected_product_data = self.search_results[selection_indices[0]]
        if selected_product_data:
            self.hide_search_popup()
            self.pos_search_entry.delete(0, tk.END)
            self.prompt_for_quantity(selected_product_data)

    def prompt_for_quantity(self, product_data):
        dialog = QuantityDialog(self, self.app, product_data, self.cart)
        self.wait_window(dialog)
        if dialog.new_quantity is not None:
            dialog.updated_cart_item['item_manual_discount_amount'] = 0.0
            dialog.updated_cart_item['item_manual_tax_percent'] = 0.0 # This will be for manual SALES tax
            
            self.cart[dialog.pid] = dialog.updated_cart_item
            self.update_cart_display()
    
    def set_quantity(self):
        selected_items = self.cart_tree.selection()
        if not selected_items:
            messagebox.showwarning("Selection Required", "Please select an item to modify.")
            return
        pid = int(selected_items[0])
        
        ### --- MODIFIED: SQL query to select new tax columns --- ###
        sql = "SELECT id, sku, name, price_per_meter, stock_quantity, discount_percent, cost_per_meter, pra_tax_percent, sales_tax_percent FROM products WHERE id=?" 
        product_data = database.execute_sql(self.db_conn, sql, (pid,), fetch='one')
        if product_data:
            self.prompt_for_quantity(product_data)

    def remove_selected_items(self):
        selected_items = self.cart_tree.selection()
        if not selected_items:
            messagebox.showwarning("No Selection", "Please select item(s) to remove.")
            return
        if messagebox.askyesno("Confirm Removal", f"Are you sure you want to remove {len(selected_items)} item(s) from the billing?"):
            for item_id in selected_items:
                if int(item_id) in self.cart:
                    del self.cart[int(item_id)]
            self.update_cart_display()

    ### --- MODIFIED: calculation function for new taxes --- ###
    def calculate_totals(self): 
        subtotal = 0
        total_discount = 0
        total_pra_tax = 0    # New
        total_sales_tax = 0  # New
        shipping = 0.0       # Always 0

        for item in self.cart.values():
            item['row_total'] = item['qty'] * item['price']
            subtotal += item['row_total']
        
        item_discounts = 0
        for item in self.cart.values():
            manual_item_discount = item.get('item_manual_discount_amount', 0.0)
            if manual_item_discount > 0:
                item_discounts += manual_item_discount * item['qty']
            else:
                product_discount_value = item.get('discount_percent', 0.0)
                item_discounts += item['row_total'] * product_discount_value
        
        try:
            store_discount_percent = float(self.store_discount_entry.get() or 0)
        except (ValueError, tk.TclError):
            store_discount_percent = 0.0
        store_discount_amount = subtotal * (store_discount_percent / 100.0)

        total_discount = item_discounts + store_discount_amount + self.manual_discount_amount

        price_after_discount = subtotal - total_discount
        
        # 1. Product-specific taxes
        product_pra_tax_amount = 0
        product_sales_tax_amount = 0
        if subtotal > 0:
             for item in self.cart.values():
                item_proportion = item['row_total'] / subtotal if subtotal != 0 else 0
                item_proportional_discount = total_discount * item_proportion
                item_taxable_value = item['row_total'] - item_proportional_discount
                
                # Get product-level taxes
                pra_tax_percent = item.get('pra_tax_percent', 0.0)
                sales_tax_percent = item.get('item_manual_tax_percent', item.get('sales_tax_percent', 0.0)) # Manual override applies to sales tax
                
                product_pra_tax_amount += item_taxable_value * (pra_tax_percent / 100.0)
                product_sales_tax_amount += item_taxable_value * (sales_tax_percent / 100.0)
        
        # 2. Store-wide taxes (applied on discounted subtotal)
        try:
            store_pra_tax_percent = float(self.store_pra_tax_entry.get() or 0)
            store_sales_tax_percent = float(self.store_sales_tax_entry.get() or 0)
        except (ValueError, tk.TclError):
            store_pra_tax_percent = 0.0
            store_sales_tax_percent = 0.0
            
        store_pra_tax_amount = price_after_discount * (store_pra_tax_percent / 100.0)
        store_sales_tax_amount = price_after_discount * (store_sales_tax_percent / 100.0)
        
        # 3. Sum up all taxes
        total_pra_tax = product_pra_tax_amount + store_pra_tax_amount + self.manual_pra_tax_amount
        total_sales_tax = product_sales_tax_amount + store_sales_tax_amount + self.manual_sales_tax_amount

        grand_total = price_after_discount + total_pra_tax + total_sales_tax
        
        return subtotal, total_discount, total_pra_tax, total_sales_tax, shipping, grand_total

    def update_cart_display(self, *args):
        for i in self.cart_tree.get_children():
            self.cart_tree.delete(i)
        
        for pid, d in sorted(self.cart.items()):
            row_total = d['qty'] * d['price']
            
            item_discount_display = ""
            manual_item_discount = d.get('item_manual_discount_amount', 0.0)
            if manual_item_discount > 0:
                discount_amount_total = manual_item_discount * d['qty']
                item_discount_display = f"Rs. {discount_amount_total:.2f}"
                row_final_price = row_total - discount_amount_total
            else:
                product_discount_percent = d.get('discount_percent', 0.0) * 100
                if product_discount_percent > 0:
                    item_discount_display = f"{product_discount_percent:.1f}%"
                row_final_price = row_total * (1 - d.get('discount_percent', 0.0))
            
            name_display = d['name']
            if d.get('item_manual_tax_percent', 0.0) > 0:
                name_display += " (*)"

            values = (
                d['sku'], name_display, int(d['qty']),
                f"Rs.{d['price']:.2f}", item_discount_display, f"Rs.{row_final_price:.2f}"
            )
            self.cart_tree.insert("", tk.END, iid=pid, values=values)
            
        subtotal, discount, pra_tax, sales_tax, shipping, grand_total = self.calculate_totals() 
        
        currency = self.app.settings.get('currency_symbol', 'Rs.')
        self.subtotal_label.config(text=f"{currency} {subtotal:,.2f}")
        self.discount_label.config(text=f"{currency} {discount:,.2f}")
        self.pra_tax_label.config(text=f"{currency} {pra_tax:,.2f}")
        self.sales_tax_label.config(text=f"{currency} {sales_tax:,.2f}")
        self.grand_total_label.config(text=f"{currency} {grand_total:,.2f}")
        
        self.change_due_label.config(text=f"{currency} 0.00")

    def open_payment_dialog(self): 
        if not self.cart:
            messagebox.showwarning("Empty Cart", "Cannot process billing with an empty cart.")
            return

        subtotal, discount, pra_tax, sales_tax, shipping, final_amount = self.calculate_totals()
        
        dialog = PaymentDialog(self, self.app, final_amount)
        self.wait_window(dialog)
        
        if dialog.payment_method and dialog.amount_paid is not None:
            self.process_payment(dialog.payment_method, dialog.amount_paid, subtotal, discount, pra_tax, sales_tax, shipping, final_amount)

    def process_payment(self, payment_method, amount_paid, subtotal, discount_amount, pra_tax_amount, sales_tax_amount, shipping_charges, final_amount): 
        balance_due = max(0, final_amount - amount_paid)
        change_due = max(0, amount_paid - final_amount)

        if amount_paid < final_amount:
            if not messagebox.askyesno("Insufficient Payment", 
                f"Payment is less than total amount.\n\nRequired: Rs. {final_amount:.2f}\nReceived: Rs. {amount_paid:.2f}\n\nProcess as partial payment?"):
                return

        customer_name = self.customer_combobox.get().strip()
        if not customer_name:
            messagebox.showerror("Client Required", "Please select or enter a client name.")
            return

        if customer_name.startswith("Walk-in"): customer_name = "Walk-in Customer"
        
        customer_data = database.execute_sql(self.db_conn, "SELECT * FROM customers WHERE name=?", (customer_name,), fetch='one')
        
        customer_id = None
        if customer_data:
            customer_id = customer_data[0]
        elif customer_name != "Walk-in Client":
            if messagebox.askyesno("New Client", f"'{customer_name}' is not in the system. Add as a new client?"):
                current_time = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                customer_id = database.execute_sql(self.db_conn, "INSERT INTO customers (name, created_at) VALUES (?, ?)", (customer_name, current_time))
                customer_data = database.execute_sql(self.db_conn, "SELECT * FROM customers WHERE id = ?", (customer_id,), fetch='one')
            else:
                return

        customer_info = dict(zip(['id', 'name', 'phone', 'address', 'loyalty_points'], customer_data)) if customer_data else {'name': 'Walk-in Customer', 'phone': 'N/A', 'address': ''}
        
        sale_id = database.execute_sql(self.db_conn, 
            """INSERT INTO sales (customer_id, user_id, subtotal, discount_amount, pra_tax_amount, sales_tax_amount, shipping_charges, final_amount, amount_paid, change_due, payment_method) 
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""", 
            (customer_id, self.app.current_user_id, subtotal, discount_amount, pra_tax_amount, sales_tax_amount, shipping_charges, final_amount, amount_paid, change_due, payment_method))

        if not sale_id:
            messagebox.showerror("Database Error", "Failed to record sale.")
            return
            
        invoice_items = []
        for pid, data in self.cart.items():
            # Note: We save the product's 'sales_tax_percent' (old tax_percent) here for consistency,
            # even though the main calculation is now done globally.
            database.execute_sql(self.db_conn, 
                "INSERT INTO sale_items (sale_id, product_id, quantity, price_per_meter_at_sale, cost_per_meter_at_sale, tax_percent_at_sale) VALUES (?, ?, ?, ?, ?, ?)", 
                (sale_id, data['id'], int(data['qty']), data['price'], data.get('cost', 0.0), data.get('sales_tax_percent', 0.0)))
            
            if data['stock'] is not None:
                database.execute_sql(self.db_conn, "UPDATE products SET stock_quantity = stock_quantity - ? WHERE id = ?", (int(data['qty']), data['id']))
            
            item_total_price = data['qty'] * data['price']
            
            item_proportional_discount = (item_total_price / subtotal) * discount_amount if subtotal > 0 else 0
            effective_discount_percent = (item_proportional_discount / item_total_price) * 100 if item_total_price > 0 else 0
            
            item_taxable_value = item_total_price - item_proportional_discount
            # Calculate item's share of the *total* taxes
            item_pra_tax = (item_taxable_value / (subtotal - discount_amount)) * pra_tax_amount if (subtotal - discount_amount) > 0 else 0
            effective_pra_tax_percent = (item_pra_tax / item_taxable_value) * 100 if item_taxable_value > 0 else 0
            item_sales_tax = (item_taxable_value / (subtotal - discount_amount)) * sales_tax_amount if (subtotal - discount_amount) > 0 else 0
            effective_sales_tax_percent = (item_sales_tax / item_taxable_value) * 100 if item_taxable_value > 0 else 0

            invoice_items.append({
                'sku': data['sku'],
                'name': data['name'],
                'qty': int(data['qty']),
                'price_per_suit': data['price'],
                'item_total_price': item_total_price,
                'final_item_discount': item_proportional_discount,
                'effective_discount_percent': effective_discount_percent,
                'final_item_pra_tax': item_pra_tax,
                'effective_pra_tax_percent': effective_pra_tax_percent,
                'final_item_sales_tax': item_sales_tax,
                'effective_sales_tax_percent': effective_sales_tax_percent,
                # Also pass the product's base tax rates
                'product_pra_tax_percent': data.get('pra_tax_percent', 0.0),
                'product_sales_tax_percent': data.get('sales_tax_percent', 0.0)
            })
        
        sale_data = {
            'id': sale_id, 'subtotal': subtotal, 'discount_amount': discount_amount, 
            'pra_tax_amount': pra_tax_amount,
            'sales_tax_amount': sales_tax_amount,
            'final_amount': final_amount, 
            'amount_paid': amount_paid, 
            'balance_due': balance_due, 
            'change_due': change_due,
            'payment_method': payment_method,
            'shipping_charges': shipping_charges,
        }
        
        cashier_name = self.app.current_user_full_name or self.app.current_user
        invoice_path = invoice_generator.generate_invoice(
            sale_data, 
            invoice_items, 
            customer_info, 
            self.app.settings,
            cashier_name
        )
        
        messagebox.showinfo("Billing Complete",
            f"Bill #{sale_id} completed successfully!\n\n"
            f"Total Amount: Rs. {final_amount:,.2f}\n"
            f"Amount Paid:  Rs. {amount_paid:,.2f}\n"
            f"Balance Due:  Rs. {balance_due:,.2f}\n"
            f"Change:       Rs. {change_due:,.2f}")
        
        if invoice_path and os.path.exists(invoice_path) and os.path.getsize(invoice_path) > 0:
            time.sleep(1)
            printer.print_receipt(invoice_path)
        
        self.clear_sale()
        self.app.dashboard_view.update_stats()

    def focus_on_listbox(self, event):
        if (self.search_popup and self.search_popup.winfo_viewable() and self.search_listbox.size() > 0):
            self.search_listbox.focus_set()
            self.search_listbox.selection_set(0)

    def cleanup_popups(self):
        if self.search_popup and self.search_popup.winfo_exists():
            self.search_popup.destroy()
            self.search_popup = None

class QuantityDialog(tk.Toplevel):
    def __init__(self, parent, app, product_data, cart):
        super().__init__(parent)
        self.app = app
        self.product_data = product_data
        self.cart = cart
        self.new_quantity = None
        self.updated_cart_item = None
        
        ### --- MODIFIED: Unpack new tax columns --- ###
        pid, sku, name, price, stock, discount, cost, pra_tax_percent, sales_tax_percent = product_data 
        self.pid = pid
        self.stock = float(stock) if stock is not None else None
        self.product_cost = float(cost) if cost is not None else 0.0
        self.product_pra_tax = float(pra_tax_percent) if pra_tax_percent is not None else 0.0
        self.product_sales_tax = float(sales_tax_percent) if sales_tax_percent is not None else 0.0
        self.product_discount = float(discount) if discount is not None else 0.0
        
        self.title("Enter Quantity / Count")
        self.transient(parent)
        self.grab_set()
        self.resizable(False, False)
        main_frame = ttk.Frame(self, padding=20)
        main_frame.pack(fill="both", expand=True)
        details_frame = ttk.LabelFrame(main_frame, text="Service / Product Details", padding=15)
        details_frame.pack(fill="x")
        details_frame.columnconfigure(1, weight=1)
        labels = ["Name:", "Code:", "Available Stock:", "Price:"]
        stock_display = "N/A (Service)" if self.stock is None else f"{int(self.stock)} units/kits"
        values = [name, sku, stock_display, f"Rs.{price:.2f}"]
        for i, (label, value) in enumerate(zip(labels, values)):
            ttk.Label(details_frame, text=label, font=self.app.get_scaled_font(10, "bold")).grid(row=i, column=0, sticky="w", padx=(0, 10))
            ttk.Label(details_frame, text=value, font=self.app.get_scaled_font(10)).grid(row=i, column=1, sticky="w")
        input_frame = ttk.Frame(main_frame)
        input_frame.pack(fill="x", pady=15)
        ttk.Label(input_frame, text="Quantity / Count:", font=self.app.get_scaled_font(10, "bold")).pack(side="left")
        self.quantity_entry = ttk.Entry(input_frame, font=self.app.get_scaled_font(12), width=10, justify="center")
        self.quantity_entry.pack(side="left", fill="x", expand=True, padx=10)
        self.quantity_entry.focus_set()
        
        if self.pid in self.cart:
            current_qty = int(self.cart[self.pid]['qty'])
            self.quantity_entry.insert(0, str(current_qty))
        else: 
            self.quantity_entry.insert(0, "1")
        self.quantity_entry.select_range(0, 'end')

        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill="x", pady=(10, 0))
        button_frame.columnconfigure((0,1), weight=1)
        ttk.Button(button_frame, text="OK", command=self._on_ok, style="success.TButton").grid(row=0, column=0, sticky="ew", padx=(0,5))
        ttk.Button(button_frame, text="Cancel", command=self.destroy, style="secondary.TButton").grid(row=0, column=1, sticky="ew", padx=(5,0))
        self.bind("<Return>", self._on_ok)
        self.bind("<Escape>", lambda e: self.destroy())

    def _on_ok(self, event=None):
        try:
            entered_qty = int(self.quantity_entry.get())

            if entered_qty <= 0:
                messagebox.showerror("Invalid Quantity", "Quantity must be greater than zero.", parent=self)
                return
            if self.stock is not None and entered_qty > self.stock:
                messagebox.showerror("Stock Limit", f"Quantity cannot exceed available stock of {int(self.stock)}.", parent=self)
                return
            
            self.new_quantity = entered_qty
            pid, sku, name, price, stock, discount, cost, pra_tax, sales_tax = self.product_data
            
            ### --- MODIFIED: Store new tax values in cart item --- ###
            self.updated_cart_item = {
                'id': pid, 'sku': sku, 'name': name, 
                'price': float(price), 
                'cost': self.product_cost,
                'qty': self.new_quantity,
                'stock': self.stock,
                'pra_tax_percent': self.product_pra_tax,     # New
                'sales_tax_percent': self.product_sales_tax, # New (replaces 'tax_percent')
                'discount_percent': self.product_discount
            }
            self.destroy()
        except ValueError:
            messagebox.showerror("Invalid Input", "Please enter a valid whole number for quantity.", parent=self)

class ItemModifyDialog(tk.Toplevel):
    def __init__(self, parent, app, item_data):
        super().__init__(parent)
        self.app = app
        self.item_data = item_data
        self.updated_item_data = item_data.copy()
        self.saved = False
        
        self.title("Modify Item")
        self.transient(parent)
        self.grab_set()
        self.resizable(False, False)
        
        main_frame = ttk.Frame(self, padding=20)
        main_frame.pack(fill="both", expand=True)
        main_frame.columnconfigure(0, weight=1)

        ttk.Label(main_frame, text=item_data['name'], font=self.app.get_scaled_font(12, "bold")).pack(anchor="w")
        ttk.Label(main_frame, text=f"Code: {item_data['sku']}", font=self.app.get_scaled_font(9)).pack(anchor="w", pady=(0, 15))

        ttk.Label(main_frame, text="Manual Discount (Rs.) per item:", font=self.app.get_scaled_font(10, "bold")).pack(anchor="w", pady=(10, 5))
        self.discount_entry = ttk.Entry(main_frame, font=self.app.get_scaled_font(10))
        self.discount_entry.pack(fill="x", ipady=4)
        self.discount_entry.insert(0, str(self.item_data.get('item_manual_discount_amount', 0.0)))

        # --- MODIFIED: Label for clarity ---
        ttk.Label(main_frame, text="Manual Sales Tax (%)", font=self.app.get_scaled_font(10, "bold")).pack(anchor="w", pady=(10, 5))
        self.tax_entry = ttk.Entry(main_frame, font=self.app.get_scaled_font(10))
        self.tax_entry.pack(fill="x", ipady=4)
        self.tax_entry.insert(0, str(self.item_data.get('item_manual_tax_percent', 0.0))) # This key is used as the manual sales tax
        
        self.discount_entry.focus_set()
        self.discount_entry.select_range(0, 'end')

        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill="x", pady=(20, 0))
        button_frame.columnconfigure((0,1), weight=1)
        ttk.Button(button_frame, text="Save Changes", command=self._on_save, style="success.TButton").grid(row=0, column=0, sticky="ew", padx=(0,5))
        ttk.Button(button_frame, text="Cancel", command=self.destroy, style="secondary.TButton").grid(row=0, column=1, sticky="ew", padx=(5,0))
        
        self.bind("<Return>", self._on_save)
        self.bind("<Escape>", lambda e: self.destroy())

    def _on_save(self, event=None):
        try:
            discount = float(self.discount_entry.get() or 0)
            tax = float(self.tax_entry.get() or 0)

            if discount < 0 or tax < 0:
                messagebox.showerror("Invalid Input", "Values cannot be negative.", parent=self)
                return
            
            self.updated_item_data['item_manual_discount_amount'] = discount
            self.updated_item_data['item_manual_tax_percent'] = tax # This key is used as the manual sales tax
            self.saved = True
            self.destroy()

        except ValueError:
            messagebox.showerror("Invalid Input", "Please enter valid numbers.", parent=self)


class PaymentDialog(tk.Toplevel):
    def __init__(self, parent, app, total_amount):
        super().__init__(parent)
        self.app = app
        self.total_amount = total_amount
        self.payment_method = None
        self.amount_paid = None
        
        self.title("Process Payment")
        self.transient(parent)
        self.grab_set()
        self.geometry(f"{self.app.get_scaled_size(450)}x{self.app.get_scaled_size(480)}")
        self.resizable(False, False)
        
        main_frame = ttk.Frame(self, padding=20)
        main_frame.pack(fill="both", expand=True)

        total_frame = ttk.Frame(main_frame, style="secondary.TFrame", padding=15)
        total_frame.pack(fill="x", pady=(0, 20))
        total_frame.columnconfigure(0, weight=1)
        ttk.Label(total_frame, text="AMOUNT DUE", style="inverse-secondary.TLabel", font=self.app.get_scaled_font(12)).pack()
        ttk.Label(total_frame, text=f"Rs. {self.total_amount:,.2f}", style="inverse-secondary.TLabel", font=self.app.get_scaled_font(24, "bold")).pack()

        ttk.Label(main_frame, text="Amount Received:", font=self.app.get_scaled_font(10, "bold")).pack(anchor="w", pady=(0, 5))
        self.amount_paid_entry = ttk.Entry(main_frame, font=self.app.get_scaled_font(16), justify="center")
        self.amount_paid_entry.pack(fill="x", ipady=10, pady=(0, 20))
        self.amount_paid_entry.insert(0, f"{self.total_amount:.2f}")
        self.amount_paid_entry.focus_set()
        self.amount_paid_entry.select_range(0, 'end')

        methods_frame = ttk.LabelFrame(main_frame, text="Select Payment Method", padding=15)
        methods_frame.pack(fill="both", expand=True)
        methods_frame.columnconfigure((0, 1), weight=1)
        methods_frame.rowconfigure((0, 1, 2), weight=1)
        
        payment_methods = ["Cash", "JazzCash", "Easypaisa", "Bank", "Online"]
        
        for i, method in enumerate(payment_methods):
            row, col = divmod(i, 2)
            btn = ttk.Button(methods_frame, text=method, style="primary.TButton", command=lambda m=method: self._on_payment_select(m))
            btn.grid(row=row, column=col, sticky="nsew", padx=5, pady=5, ipady=15)
        
        self.bind("<Return>", lambda e: self._on_payment_select("Cash"))
        self.bind("<Escape>", lambda e: self.destroy())

    def _on_payment_select(self, method):
        try:
            paid_value = float(self.amount_paid_entry.get())
            if paid_value < 0:
                messagebox.showerror("Invalid Amount", "Amount paid cannot be negative.", parent=self)
                return
            self.amount_paid = paid_value
            self.payment_method = method
            self.destroy()
        except ValueError:
            messagebox.showerror("Invalid Input", "Please enter a valid number for the amount received.", parent=self)