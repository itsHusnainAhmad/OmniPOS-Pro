# views/invoice_view.py
import tkinter as tk
from tkinter import ttk, messagebox
import database
import printer
import os
import webbrowser

class InvoiceView(ttk.Frame):
    def __init__(self, parent, app_instance):
        super().__init__(parent)
        self.parent = parent
        self.app = app_instance
        self.db_conn = self.app.db_conn

        # --- MODIFIED: Tab Name ---
        self.parent.add(self, text="Bills & Receipts") 
        
        self._create_widgets()
        self.load_invoices()

    def _create_widgets(self):
        main_frame = ttk.Frame(self, padding=self.app.get_scaled_size(15))
        main_frame.pack(fill=tk.BOTH, expand=True)
        main_frame.rowconfigure(2, weight=1) # Row index 2 (treeview frame) gets weight
        main_frame.columnconfigure(0, weight=1)

        # --- MODIFIED: Title ---
        title_label = ttk.Label(main_frame, text="Bills & Receipts Management", font=self.app.get_scaled_font(18, "bold"))
        title_label.grid(row=0, column=0, sticky="w", pady=(0, 15))

        filter_frame = ttk.LabelFrame(main_frame, text="Search & Filters", padding=self.app.get_scaled_size(15))
        filter_frame.grid(row=1, column=0, sticky="ew", pady=(0, 15))
        filter_frame.columnconfigure(0, weight=1) # Make search entry expand
        
        # --- MODIFIED: Search Label ---
        ttk.Label(filter_frame, text="Search by Bill ID or Customer Name:").grid(row=0, column=0, sticky="w", padx=5, pady=5)
        self.search_entry = ttk.Entry(filter_frame, font=self.app.get_scaled_font(10))
        self.search_entry.grid(row=1, column=0, sticky="ew", padx=5, pady=(0,10))
        self.search_entry.bind("<Return>", self.load_invoices)
        
        ttk.Label(filter_frame, text="Filter by Payment Method:").grid(row=0, column=1, sticky="w", padx=5, pady=5)
        # --- MODIFIED: Removed COD ---
        payment_methods = ["All", "Cash", "JazzCash", "Easypaisa", "Bank", "Online"] 
        self.payment_filter_combo = ttk.Combobox(filter_frame, values=payment_methods, state="readonly", font=self.app.get_scaled_font(10))
        self.payment_filter_combo.grid(row=1, column=1, sticky="ew", padx=5, pady=(0,10))
        self.payment_filter_combo.set("All")
        self.payment_filter_combo.bind("<<ComboboxSelected>>", self.load_invoices)

        btn_frame = ttk.Frame(filter_frame)
        btn_frame.grid(row=1, column=2, sticky="e", padx=5)
        ttk.Button(btn_frame, text="Apply", command=self.load_invoices).pack(side="left", padx=(0,5))
        ttk.Button(btn_frame, text="Reset", command=self.reset_filters, style="secondary.TButton").pack(side="left")

        action_frame = ttk.Frame(main_frame)
        action_frame.grid(row=3, column=0, sticky="e", pady=(self.app.get_scaled_size(15), 0))
        
        btn_padding = self.app.get_scaled_size(8)
        # --- MODIFIED: Button Texts ---
        ttk.Button(action_frame, text="View Receipt", command=self.view_selected_invoice, style="info.TButton", padding=(btn_padding, btn_padding)).pack(side="left", padx=(0, 5))
        ttk.Button(action_frame, text="Print Receipt", command=self.print_selected_invoice, style="success.TButton", padding=(btn_padding, btn_padding)).pack(side="left", padx=(0, 5))
        ttk.Button(action_frame, text="Delete Selected", command=self.delete_selected_invoice, style="danger.TButton", padding=(btn_padding, btn_padding)).pack(side="left")

        tree_frame = ttk.Frame(main_frame)
        tree_frame.grid(row=2, column=0, sticky="nsew")
        tree_frame.rowconfigure(0, weight=1)
        tree_frame.columnconfigure(0, weight=1)

        # --- MODIFIED: Column Names ---
        cols = ("id", "date", "customer", "total", "payment_method") # Renamed 'customer' to 'customer'
        self.invoice_tree = ttk.Treeview(tree_frame, columns=cols, show="headings", style="primary.Treeview")
        
        self.invoice_tree.heading('id', text='Bill ID'); # Renamed
        self.invoice_tree.heading('date', text='Date & Time'); 
        self.invoice_tree.heading('customer', text='Customer Name'); # Renamed
        self.invoice_tree.heading('total', text='Total Amount'); 
        self.invoice_tree.heading('payment_method', text='Payment Method')
        
        self.invoice_tree.column('id', width=self.app.get_scaled_size(80), anchor=tk.W); 
        self.invoice_tree.column('date', width=self.app.get_scaled_size(200), anchor=tk.W); 
        self.invoice_tree.column('customer', width=self.app.get_scaled_size(250), anchor=tk.W); # Renamed
        self.invoice_tree.column('total', width=self.app.get_scaled_size(120), anchor=tk.E); 
        self.invoice_tree.column('payment_method', width=self.app.get_scaled_size(120), anchor=tk.CENTER)

        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.invoice_tree.yview)
        self.invoice_tree.configure(yscrollcommand=scrollbar.set)
        
        self.invoice_tree.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")

    def load_invoices(self, event=None):
        for i in self.invoice_tree.get_children():
            self.invoice_tree.delete(i)
        
        search_term = self.search_entry.get().strip()
        payment_method = self.payment_filter_combo.get()
        
        # --- MODIFIED: Join with customers table renamed as 'c' ---
        base_sql = "SELECT s.id, s.sale_date, c.name, s.final_amount, s.payment_method FROM sales s LEFT JOIN customers c ON s.customer_id = c.id"
        where_clauses, params = [], []
        
        # Search by sale ID (numeric part only) or customer name
        if search_term:
            search_id = ''.join(filter(str.isdigit, search_term)) # Extract digits for ID search
            if search_id:
                 where_clauses.append("(s.id LIKE ? OR c.name LIKE ?)")
                 params.extend([f"%{search_id}%", f"%{search_term}%"])
            else:
                 where_clauses.append("c.name LIKE ?")
                 params.append(f"%{search_term}%")
        
        if payment_method and payment_method != "All":
            where_clauses.append("s.payment_method = ?")
            params.append(payment_method)
            
        if where_clauses: base_sql += " WHERE " + " AND ".join(where_clauses)
        base_sql += " ORDER BY s.id DESC"
        
        invoices = database.execute_sql(self.db_conn, base_sql, tuple(params), fetch='all')
        
        for inv in invoices:
            sale_id, sale_date, cust_name, total, p_method = inv
            # --- MODIFIED: Default customer name ---
            customer = cust_name if cust_name is not None else "Walk-in Customer" 
            formatted_date = tk.StringVar(value=sale_date).get().split('.')[0] # Basic format
            # --- MODIFIED: Invoice ID Prefix ---
            values = (f"SRV-{sale_id}", formatted_date, customer, f"Rs. {total:.2f}", p_method) 
            self.invoice_tree.insert("", tk.END, iid=sale_id, values=values)

    def reset_filters(self):
        self.search_entry.delete(0, tk.END)
        self.payment_filter_combo.set("All")
        self.load_invoices()

    def get_selected_invoice_path(self, sale_id):
        # --- MODIFIED: Filename prefix ---
        invoice_filename = f"RECEIPT_SRV-{sale_id}.pdf" 
        return os.path.join("invoices", invoice_filename)

    def view_selected_invoice(self):
        selected_items = self.invoice_tree.selection()
        if not selected_items: messagebox.showwarning("No Selection", "Please select a bill/receipt to view."); return # Renamed
        sale_id = selected_items[0]
        invoice_path = self.get_selected_invoice_path(sale_id)
        if os.path.exists(invoice_path):
            try: os.startfile(invoice_path)
            except AttributeError: webbrowser.open(invoice_path) # Fallback for non-Windows
        else: messagebox.showerror("File Not Found", f"The receipt file '{os.path.basename(invoice_path)}' could not be found.")

    def print_selected_invoice(self):
        selected_items = self.invoice_tree.selection()
        if not selected_items: messagebox.showwarning("No Selection", "Please select a bill/receipt to print."); return # Renamed
        sale_id = selected_items[0]
        invoice_path = self.get_selected_invoice_path(sale_id)
        if os.path.exists(invoice_path):
            if messagebox.askyesno("Confirm Print", f"Are you sure you want to print this receipt?"): # Renamed
                printer.print_receipt(invoice_path)
        else: messagebox.showerror("File Not Found", f"The receipt file '{os.path.basename(invoice_path)}' could not be found.")

    def delete_selected_invoice(self):
        selected_items = self.invoice_tree.selection()
        if not selected_items: messagebox.showwarning("No Selection", "Please select bill(s)/receipt(s) to delete."); return # Renamed

        # --- MODIFIED: Message text ---
        msg = f"Are you sure you want to permanently delete {len(selected_items)} bill(s)?\n\nThis will RESTOCK the items/products used (if applicable) and CANNOT be undone." 
        if not messagebox.askyesno("Confirm Deletion", msg): return

        try:
            items_restocked_count = 0
            for sale_id in selected_items:
                cursor = self.db_conn.cursor()
                # Use correct column names for beauty parlour (quantity is units)
                sale_items = cursor.execute("SELECT product_id, quantity FROM sale_items WHERE sale_id = ?", (sale_id,)).fetchall()
                
                for product_id, quantity in sale_items:
                    # Restock using integer quantity
                    cursor.execute("UPDATE products SET stock_quantity = stock_quantity + ? WHERE id = ?", (int(quantity), product_id))
                    items_restocked_count += int(quantity)

                cursor.execute("DELETE FROM sale_items WHERE sale_id = ?", (sale_id,))
                cursor.execute("DELETE FROM sales WHERE id = ?", (sale_id,))
                
                self.db_conn.commit()

                invoice_path = self.get_selected_invoice_path(sale_id)
                if os.path.exists(invoice_path): os.remove(invoice_path)

            # --- MODIFIED: Success Message ---
            messagebox.showinfo("Success", f"{len(selected_items)} bill(s) deleted successfully. {items_restocked_count} units/kits restocked.")
            self.load_invoices()
        except Exception as e:
            self.db_conn.rollback()
            messagebox.showerror("Error", f"An error occurred during deletion:\n{e}")