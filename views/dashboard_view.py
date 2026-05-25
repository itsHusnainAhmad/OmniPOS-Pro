# views/dashboard_view.py
import tkinter as tk
from tkinter import ttk
import database
import datetime

class DashboardView(ttk.Frame):
    def __init__(self, parent, app_instance):
        super().__init__(parent, padding=20)
        self.parent = parent
        self.app = app_instance
        self.db_conn = self.app.db_conn
        
        self.parent.add(self, text="Dashboard")

        # Top stats frame
        stats_frame = ttk.Frame(self)
        stats_frame.pack(fill=tk.X, pady=10)

        # --- MODIFIED: KPI Card Titles ---
        self.services_today_card = self.create_stat_card(stats_frame, "Services Today", "Rs. 0.00", "primary")
        self.earnings_today_card = self.create_stat_card(stats_frame, "Earnings Today", "Rs. 0.00", "success")
        self.total_items_card = self.create_stat_card(stats_frame, "Services / Items", "0", "info")
        self.total_clients_card = self.create_stat_card(stats_frame, "Customers", "0", "warning")

        # Quick Actions
        quick_actions_frame = ttk.LabelFrame(self, text="Quick Actions", padding=15)
        quick_actions_frame.pack(fill=tk.X, pady=10)
        
        quick_actions_frame.columnconfigure(0, weight=1)
        quick_actions_frame.columnconfigure(1, weight=1)
        quick_actions_frame.columnconfigure(2, weight=1)

        # --- MODIFIED: Quick Action Button Labels ---
        if self.app.current_role == 'Admin':
            ttk.Button(quick_actions_frame, text="New Billing", command=self.app.show_pos, style="success.TButton").grid(row=0, column=0, padx=5, pady=5, sticky="ew")
            ttk.Button(quick_actions_frame, text="Add Service / Item", command=self.app.show_products, style="primary.TButton").grid(row=0, column=1, padx=5, pady=5, sticky="ew")
            ttk.Button(quick_actions_frame, text="Daily Summary", command=self.app.show_reports, style="info.TButton").grid(row=0, column=2, padx=5, pady=5, sticky="ew")
        else: # For Cashier
            ttk.Button(quick_actions_frame, text="New Billing", command=self.app.show_pos, style="success.TButton").grid(row=0, column=0, padx=5, pady=5, sticky="ew", columnspan=3)

        # Low Stock Alerts
        # --- MODIFIED: Low Stock Title ---
        low_stock_frame = ttk.LabelFrame(self, text="Low Product Stock", padding=15)
        low_stock_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        low_stock_frame.rowconfigure(0, weight=1) 
        low_stock_frame.columnconfigure(0, weight=1)

        tree_frame = ttk.Frame(low_stock_frame)
        tree_frame.grid(row=0, column=0, sticky='nsew')
        
        tree_scroll = ttk.Scrollbar(tree_frame)
        tree_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        cols = ('Sku', 'Name', 'Stock Quantity')
        self.low_stock_tree = ttk.Treeview(tree_frame, columns=cols, show='headings', yscrollcommand=tree_scroll.set, selectmode="none")
        for col in cols:
            self.low_stock_tree.heading(col, text=col.replace('_', ' ').title())
            self.low_stock_tree.column(col, anchor=tk.CENTER, width=150)
        
        self.low_stock_tree.pack(fill=tk.BOTH, expand=True)
        tree_scroll.config(command=self.low_stock_tree.yview)

        self.update_stats()

    def create_stat_card(self, parent, title, value, bootstyle):
        card = ttk.Frame(parent, bootstyle=bootstyle, relief="solid", borderwidth=1, padding=5)
        card.pack(side=tk.LEFT, expand=True, fill=tk.BOTH, padx=5, pady=5)
        ttk.Label(card, text=title, anchor=tk.CENTER, font=("Helvetica", 10)).pack(fill=tk.X, pady=(5,0))
        value_label = ttk.Label(card, text=value, anchor=tk.CENTER, font=("Helvetica", 20, "bold"), padding=(0, 10))
        value_label.pack(fill=tk.BOTH, expand=True)
        return value_label

    def update_stats(self):
        try:
            # Sales Today
            today_start = datetime.datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
            today_end = datetime.datetime.now().replace(hour=23, minute=59, second=59, microsecond=999999)
            
            sales_today = database.execute_sql(self.db_conn, 
                                                "SELECT SUM(final_amount) FROM sales WHERE sale_date BETWEEN ? AND ?", 
                                                (today_start.strftime('%Y-%m-%d %H:%M:%S'), today_end.strftime('%Y-%m-%d %H:%M:%S')), 
                                                fetch='one')
            self.services_today_card.config(text=f"{self.app.settings.get('currency_symbol', 'Rs.')} {sales_today[0]:.2f}" if sales_today and sales_today[0] else f"{self.app.settings.get('currency_symbol', 'Rs.')} 0.00")

            # Profit Today
            # !! IMPORTANT: This profit calculation might need updating in pos_view.py !!
            # It currently assumes cost/price per meter. If you sell units, this needs changing
            # where the sale_items are inserted in pos_view.py.
            profit_query = """
                SELECT SUM((si.quantity / 7.0) * (si.price_per_meter_at_sale - si.cost_per_meter_at_sale)) 
                FROM sale_items si 
                JOIN sales s ON si.sale_id = s.id 
                WHERE s.sale_date BETWEEN ? AND ?
            """
            profit_today = database.execute_sql(self.db_conn, 
                                                profit_query,
                                                (today_start.strftime('%Y-%m-%d %H:%M:%S'), today_end.strftime('%Y-%m-%d %H:%M:%S')),
                                                fetch='one')
            self.earnings_today_card.config(text=f"{self.app.settings.get('currency_symbol', 'Rs.')} {profit_today[0]:.2f}" if profit_today and profit_today[0] else f"{self.app.settings.get('currency_symbol', 'Rs.')} 0.00")

            # Total Products/Services
            total_items = database.execute_sql(self.db_conn, "SELECT COUNT(*) FROM products", fetch='one')
            self.total_items_card.config(text=str(total_items[0]) if total_items else "0")

            # Total Customers
            total_clients = database.execute_sql(self.db_conn, "SELECT COUNT(*) FROM customers", fetch='one')
            self.total_clients_card.config(text=str(total_clients[0]) if total_clients else "0")

            # Low Stock Alerts
            for i in self.low_stock_tree.get_children():
                self.low_stock_tree.delete(i)
            
            # Assuming low stock threshold is 5 units for beauty products
            low_stock_products = database.execute_sql(self.db_conn, "SELECT sku, name, stock_quantity FROM products WHERE stock_quantity <= 5 AND stock_quantity > 0 ORDER BY stock_quantity ASC", fetch='all')

            if low_stock_products:
                for product in low_stock_products:
                    # Display stock as whole numbers (units)
                    self.low_stock_tree.insert("", tk.END, values=(product[0], product[1], int(product[2]))) 
            else:
                self.low_stock_tree.insert("", tk.END, values=("", "No low stock products found.", ""))
        
        except Exception as e:
            print(f"Error updating dashboard stats: {e}")
            # Optionally show an error message to the user
            # messagebox.showerror("Dashboard Error", "Could not update dashboard statistics.")