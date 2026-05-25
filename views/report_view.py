# views/report_view.py
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import pandas as pd
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import datetime
import ttkbootstrap as tb
import database # <-- FIX: This line is included

class ReportView(ttk.Frame):
    def __init__(self, parent, app_instance):
        super().__init__(parent, padding=20)
        self.parent = parent
        self.app = app_instance
        self.db_conn = self.app.db_conn
        
        self.parent.add(self, text="Reports")
        
        self.current_report_df = None
        self.fig_sales, self.fig_products, self.fig_category = None, None, None

        self._create_widgets()
        self.set_default_dates()
        # Initial refresh is called from main.py when tab is selected

    def _create_widgets(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1) # Row for charts needs weight

        # --- Header and Filters ---
        header_frame = ttk.Frame(self)
        header_frame.grid(row=0, column=0, sticky="ew", pady=(0, 20))
        header_frame.columnconfigure(1, weight=1)

        ttk.Label(header_frame, text="Analytics Dashboard", font=self.app.get_scaled_font(22, "bold")).pack(side="left")

        filter_frame = ttk.LabelFrame(header_frame, text="Date Range", style="Card.TFrame", padding=10)
        filter_frame.pack(side="right")
        
        today = datetime.date.today()
        self.start_date_entry = tb.DateEntry(filter_frame, bootstyle="primary", firstweekday=0, dateformat="%Y-%m-%d")
        self.start_date_entry.pack(side="left", padx=5)
        
        ttk.Label(filter_frame, text="to").pack(side="left", padx=5)
        
        self.end_date_entry = tb.DateEntry(filter_frame, bootstyle="primary", firstweekday=0, dateformat="%Y-%m-%d")
        self.end_date_entry.pack(side="left", padx=5)
        
        ttk.Button(filter_frame, text="Refresh", command=self.refresh_all_reports, style="primary.TButton").pack(side="left", padx=5)
        self.export_button = ttk.Button(filter_frame, text="Export Data", command=self.export_to_excel, style="success.TButton")
        self.export_button.pack(side="left", padx=(10, 0))

        # --- KPI Cards ---
        kpi_frame = ttk.Frame(self)
        kpi_frame.grid(row=1, column=0, sticky="ew", pady=(0, 15))
        kpi_frame.columnconfigure((0,1,2,3), weight=1)

        # --- MODIFIED: Swapped styles for Sales and Profit ---
        self.kpi_sales = self._create_kpi_card(kpi_frame, "Total Sales", "Rs. 0.00", "success")
        self.kpi_sales.grid(row=0, column=0, sticky="ew", padx=(0,10))
        
        self.kpi_profit = self._create_kpi_card(kpi_frame, "Total Profit", "Rs. 0.00", "info")
        self.kpi_profit.grid(row=0, column=1, sticky="ew", padx=10)
        
        self.kpi_orders = self._create_kpi_card(kpi_frame, "Total Orders", "0", "warning")
        self.kpi_orders.grid(row=0, column=2, sticky="ew", padx=10)
        
        self.kpi_customers = self._create_kpi_card(kpi_frame, "New Customers", "0", "danger") # Renamed
        self.kpi_customers.grid(row=0, column=3, sticky="ew", padx=(10,0))
        
        # --- Charts and Data Table Notebook ---
        charts_notebook = ttk.Notebook(self)
        charts_notebook.grid(row=2, column=0, sticky="nsew")

        self.chart_frame_1 = ttk.Frame(charts_notebook); charts_notebook.add(self.chart_frame_1, text="Sales Overview")
        self.chart_frame_2 = ttk.Frame(charts_notebook); charts_notebook.add(self.chart_frame_2, text="Product & Category Performance")
        self.data_frame = ttk.Frame(charts_notebook); charts_notebook.add(self.data_frame, text="Detailed Sales Data")

        # Layout for chart frames
        self.chart_frame_1.columnconfigure(0, weight=1)
        self.chart_frame_1.rowconfigure(0, weight=1)
        self.chart_frame_2.columnconfigure((0,1), weight=1)
        self.chart_frame_2.rowconfigure(0, weight=1)
        
        # Canvas for charts
        self.canvas_sales = self._create_chart_canvas(self.chart_frame_1, 0, 0)
        self.canvas_products = self._create_chart_canvas(self.chart_frame_2, 0, 0)
        self.canvas_category = self._create_chart_canvas(self.chart_frame_2, 0, 1)

        # Data Table
        self.data_frame.columnconfigure(0, weight=1)
        self.data_frame.rowconfigure(0, weight=1)
        self.tree = ttk.Treeview(self.data_frame, show="headings", style="primary.Treeview")
        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb = ttk.Scrollbar(self.data_frame, orient="vertical", command=self.tree.yview)
        vsb.grid(row=0, column=1, sticky="ns")
        hsb = ttk.Scrollbar(self.data_frame, orient="horizontal", command=self.tree.xview)
        hsb.grid(row=1, column=0, sticky="ew")
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
    
    def _create_kpi_card(self, parent, title, value, bootstyle):
        frame = ttk.Frame(parent, style=f"{bootstyle}.TFrame", padding=15)
        ttk.Label(frame, text=title, font=self.app.get_scaled_font(12), style=f"inverse-{bootstyle}.TLabel").pack()
        value_label = ttk.Label(frame, text=value, font=self.app.get_scaled_font(24, "bold"), style=f"inverse-{bootstyle}.TLabel")
        value_label.pack()
        return frame

    def _create_chart_canvas(self, parent, r, c):
        frame = ttk.LabelFrame(parent, text="", style="Card.TFrame", padding=10) 
        frame.grid(row=r, column=c, sticky="nsew", padx=5, pady=5)
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(0, weight=1)
        placeholder = ttk.Label(frame, text="Loading chart...", anchor="center")
        placeholder.grid(row=0, column=0, sticky="nsew")
        frame.placeholder = placeholder
        return frame
    
    def set_default_dates(self):
        today = datetime.date.today()
        first_day_of_month = today.replace(day=1)
        self.start_date_entry.set_date(first_day_of_month)
        self.end_date_entry.set_date(today)

    # --- THIS IS THE FUNCTION THAT WAS MISSING ---
    def refresh_all_reports(self):
        start_date_obj = self.start_date_entry.get_date()
        end_date_obj = self.end_date_entry.get_date()
        
        if not start_date_obj or not end_date_obj:
            messagebox.showwarning("Invalid Date", "Please select valid start and end dates.")
            return
            
        start_date = start_date_obj.strftime("%Y-%m-%d")
        end_date = end_date_obj.strftime("%Y-%m-%d") + " 23:59:59"

        try:
            self._update_kpis(start_date, end_date)
            self._update_sales_profit_chart(start_date, end_date)
            self._update_top_products_chart(start_date, end_date)
            self._update_category_chart(start_date, end_date)
            self._update_data_table(start_date, end_date)
        except Exception as e:
            messagebox.showerror("Report Error", f"An error occurred while refreshing reports: {e}")
            self._clear_chart_canvas(self.canvas_sales)
            self._clear_chart_canvas(self.canvas_products)
            self._clear_chart_canvas(self.canvas_category)
            self.tree.delete(*self.tree.get_children())

    def _update_kpis(self, start_date, end_date):
        # Sales and Orders
        query_sales = "SELECT SUM(final_amount), COUNT(id) FROM sales WHERE sale_date BETWEEN ? AND ?"
        sales_data = database.execute_sql(self.db_conn, query_sales, (start_date, end_date), 'one')
        total_sales = sales_data[0] if sales_data and sales_data[0] is not None else 0
        total_orders = sales_data[1] if sales_data and sales_data[1] is not None else 0

        # Profit (Using correct calculation for units/services)
        query_profit = """
            SELECT SUM(si.quantity * (si.price_per_meter_at_sale - si.cost_per_meter_at_sale))
            FROM sale_items si
            JOIN sales s ON si.sale_id = s.id
            WHERE s.sale_date BETWEEN ? AND ?
        """
        profit_data = database.execute_sql(self.db_conn, query_profit, (start_date, end_date), 'one')
        total_profit = profit_data[0] if profit_data and profit_data[0] is not None else 0

        # New Customers
        new_customers = "N/A"
        try:
            cursor = self.db_conn.cursor()
            cursor.execute("PRAGMA table_info(customers)")
            columns = [info[1] for info in cursor.fetchall()]
            if 'created_at' in columns:
                 query_customers = "SELECT COUNT(id) FROM customers WHERE date(created_at) BETWEEN date(?) AND date(?)"
                 cust_data = database.execute_sql(self.db_conn, query_customers, (start_date.split(' ')[0], end_date.split(' ')[0]), 'one')
                 new_customers = cust_data[0] if cust_data and cust_data[0] is not None else 0
            else:
                print("Note: 'created_at' column not found in 'customers' table for New Customers KPI.")
        except Exception as e:
            print(f"Error checking/querying new customers: {e}")

        currency = self.app.settings.get('currency_symbol', 'Rs.')
        self.kpi_sales.winfo_children()[1].config(text=f"{currency} {total_sales:,.2f}")
        self.kpi_profit.winfo_children()[1].config(text=f"{currency} {total_profit:,.2f}")
        self.kpi_orders.winfo_children()[1].config(text=f"{total_orders}")
        self.kpi_customers.winfo_children()[1].config(text=str(new_customers))
        
    def _clear_chart_canvas(self, canvas_container):
         for widget in canvas_container.winfo_children():
             widget.destroy()
         placeholder = ttk.Label(canvas_container, text="Loading chart...", anchor="center")
         placeholder.grid(row=0, column=0, sticky="nsew")
         canvas_container.placeholder = placeholder

    def _plot_chart(self, fig_container, canvas_container, df, kind, x_col, y_col, title, color):
        self._clear_chart_canvas(canvas_container)
        if df is None or df.empty:
            canvas_container.placeholder.config(text="No data for this period.")
            return
        else:
             if hasattr(canvas_container, 'placeholder'):
                 canvas_container.placeholder.destroy()
                 delattr(canvas_container, 'placeholder')

        fig_container = Figure(figsize=(5, 4), dpi=100)
        ax = fig_container.add_subplot(111)
        
        df.plot(kind=kind, x=x_col, y=y_col, ax=ax, legend=False, color=color, rot=0)
        
        ax.set_title(title, fontsize=14)
        ax.set_xlabel("")
        ax.set_ylabel("")
        ax.grid(axis='y', linestyle='--', alpha=0.7)
        fig_container.tight_layout(pad=2.0)

        canvas = FigureCanvasTkAgg(fig_container, master=canvas_container)
        canvas_widget = canvas.get_tk_widget()
        canvas_widget.grid(row=0, column=0, sticky="nsew")
        canvas_container.canvas_widget = canvas_widget
        canvas_container.figure = fig_container

    def _update_sales_profit_chart(self, start_date, end_date):
        query = """
            SELECT
                date(s.sale_date) as Date,
                SUM(s.final_amount) as Sales,
                SUM(si.quantity * (si.price_per_meter_at_sale - si.cost_per_meter_at_sale)) as Profit
            FROM sales s
            JOIN sale_items si ON s.id = si.sale_id
            WHERE s.sale_date BETWEEN ? AND ?
            GROUP BY Date
            ORDER BY Date
        """
        df = pd.read_sql_query(query, self.db_conn, params=(start_date, end_date))
        self._plot_sales_profit(df)
        
    def _plot_sales_profit(self, df):
        self._clear_chart_canvas(self.canvas_sales)
        if df is None or df.empty:
            self.canvas_sales.placeholder.config(text="No sales data for this period.")
            return
        else:
             if hasattr(self.canvas_sales, 'placeholder'):
                 self.canvas_sales.placeholder.destroy()
                 delattr(self.canvas_sales, 'placeholder')

        self.fig_sales = Figure(figsize=(5, 4), dpi=100)
        ax = self.fig_sales.add_subplot(111)
        ax.plot(df['Date'], df['Sales'], label='Sales', color=self.app.style.colors.primary)
        ax.plot(df['Date'], df['Profit'], label='Profit', color=self.app.style.colors.success)
        ax.set_title("Sales & Profit Over Time", fontsize=14)
        ax.legend()
        ax.grid(axis='y', linestyle='--', alpha=0.7)
        self.fig_sales.autofmt_xdate(rotation=30)
        self.fig_sales.tight_layout(pad=2.0)
        canvas = FigureCanvasTkAgg(self.fig_sales, master=self.canvas_sales)
        canvas_widget = canvas.get_tk_widget()
        canvas_widget.grid(row=0, column=0, sticky="nsew")
        self.canvas_sales.canvas_widget = canvas_widget
        self.canvas_sales.figure = self.fig_sales

    def _update_top_products_chart(self, start_date, end_date):
        query = """
            SELECT p.name, SUM(si.quantity) as Units_Sold
            FROM sale_items si JOIN products p ON si.product_id = p.id JOIN sales s ON si.sale_id = s.id
            WHERE s.sale_date BETWEEN ? AND ?
            GROUP BY p.name ORDER BY Units_Sold DESC LIMIT 10
        """
        df = pd.read_sql_query(query, self.db_conn, params=(start_date, end_date))
        df.rename(columns={'name': 'Service/Item'}, inplace=True)
        self._plot_chart(self.fig_products, self.canvas_products, df.iloc[::-1], 'barh', 'Service/Item', 'Units_Sold', "Top Services / Items", self.app.style.colors.info)

    def _update_category_chart(self, start_date, end_date):
        query = """
            SELECT p.category, SUM(s.final_amount) as Total_Sales
            FROM sales s JOIN sale_items si ON s.id = si.sale_id JOIN products p ON si.product_id = p.id
            WHERE s.sale_date BETWEEN ? AND ? AND p.category IS NOT NULL AND p.category != ''
            GROUP BY p.category ORDER BY Total_Sales DESC
        """
        df = pd.read_sql_query(query, self.db_conn, params=(start_date, end_date))
        self._plot_pie_chart(df)

    def _plot_pie_chart(self, df):
        self._clear_chart_canvas(self.canvas_category)
        if df is None or df.empty:
            self.canvas_category.placeholder.config(text="No category data.")
            return
        else:
             if hasattr(self.canvas_category, 'placeholder'):
                 self.canvas_category.placeholder.destroy()
                 delattr(self.canvas_category, 'placeholder')

        self.fig_category = Figure(figsize=(5, 4), dpi=100)
        ax = self.fig_category.add_subplot(111)
        df.set_index('category', inplace=True)
        
        explode = [0.1] + [0] * (len(df) - 1) if len(df) > 1 else None
        
        df.plot(kind='pie', y='Total_Sales', ax=ax, autopct='%1.1f%%', startangle=90, legend=False, explode=explode)
        ax.set_ylabel('')
        ax.set_title("Sales by Category", fontsize=14)
        self.fig_category.tight_layout(pad=2.0)
        canvas = FigureCanvasTkAgg(self.fig_category, master=self.canvas_category)
        canvas_widget = canvas.get_tk_widget()
        canvas_widget.grid(row=0, column=0, sticky="nsew")
        self.canvas_category.canvas_widget = canvas_widget
        self.canvas_category.figure = self.fig_category

    def _update_data_table(self, start_date, end_date):
        # --- FIX: Updated SQL query to use new tax columns ---
        query = """
            SELECT 
                s.id as SaleID, 
                date(s.sale_date) as Date, 
                c.name as Customer, 
                p.name as Item, 
                si.quantity as Qty, 
                si.price_per_meter_at_sale as Price, 
                (si.quantity * si.price_per_meter_at_sale) as Subtotal,
                -- Calculate discount's share of the total discount
                CASE WHEN s.subtotal > 0 THEN ( (si.quantity * si.price_per_meter_at_sale) / s.subtotal) * s.discount_amount ELSE 0 END as Discount,
                -- Calculate this item's share of the *two* new tax columns
                CASE WHEN (s.subtotal - s.discount_amount) > 0 THEN (((si.quantity * si.price_per_meter_at_sale) - (CASE WHEN s.subtotal > 0 THEN ( (si.quantity * si.price_per_meter_at_sale) / s.subtotal) * s.discount_amount ELSE 0 END)) / (s.subtotal - s.discount_amount)) * (s.pra_tax_amount) ELSE 0 END as PRA_Tax,
                CASE WHEN (s.subtotal - s.discount_amount) > 0 THEN (((si.quantity * si.price_per_meter_at_sale) - (CASE WHEN s.subtotal > 0 THEN ( (si.quantity * si.price_per_meter_at_sale) / s.subtotal) * s.discount_amount ELSE 0 END)) / (s.subtotal - s.discount_amount)) * (s.sales_tax_amount) ELSE 0 END as Sales_Tax,
                s.final_amount as Total
            FROM sales s 
            LEFT JOIN customers c ON s.customer_id = c.id
            JOIN sale_items si ON s.id = si.sale_id
            JOIN products p ON si.product_id = p.id
            WHERE s.sale_date BETWEEN ? AND ?
            ORDER BY s.sale_date DESC, s.id DESC
        """
        df = pd.read_sql_query(query, self.db_conn, params=(start_date, end_date))
        self.current_report_df = df # Store this for export

        self.tree.delete(*self.tree.get_children())
        if not df.empty:
            self.tree["columns"] = list(df.columns)
            for col in self.tree["columns"]:
                width = 100
                if col == 'SaleID': width = 50
                elif col == 'Date': width = 90
                elif col == 'Customer': width = 150
                elif col == 'Item': width = 200
                elif col == 'Qty': width = 50
                
                self.tree.heading(col, text=col.replace('_', ' ').title())
                self.tree.column(col, width=width, anchor='w' if col in ['Customer', 'Item'] else 'e')

            for index, row in df.iterrows():
                formatted_values = []
                for col in df.columns:
                    val = row[col]
                    if pd.isna(val):
                        formatted_values.append('')
                    elif isinstance(val, (int, float)):
                        if col in ['Qty']:
                            formatted_values.append(int(val) if not pd.isna(val) else 0)
                        elif col in ['Price', 'Subtotal', 'Discount', 'PRA_Tax', 'Sales_Tax', 'Total']:
                             formatted_values.append(f"{self.app.settings.get('currency_symbol', 'Rs.')} {val:,.2f}")
                        else:
                            formatted_values.append(val)
                    else:
                        formatted_values.append(val) 
                self.tree.insert("", "end", values=formatted_values)

    def export_to_excel(self):
        if self.current_report_df is None or self.current_report_df.empty:
            messagebox.showwarning("No Data", "There is no detailed sales data to export for the selected period.")
            return

        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        initial_filename = f"Detailed_Sales_Data_{timestamp}.xlsx"

        file_path = filedialog.asksaveasfilename(
            title="Save Detailed Sales Data to Excel",
            initialfile=initial_filename,
            defaultextension=".xlsx",
            filetypes=[("Excel Files", "*.xlsx")]
        )

        if file_path:
            try:
                export_df = self.current_report_df.copy()
                export_df.rename(columns={
                    'SaleID': 'Sale ID',
                    'Customer': 'Customer Name',
                    'Item': 'Service/Item',
                    'Qty': 'Quantity',
                    'Price': 'Unit Price',
                    'Subtotal': 'Item Subtotal',
                    'Discount': 'Item Discount (Approx)',
                    'PRA_Tax': 'Item PRA Tax (Approx)',
                    'Sales_Tax': 'Item Sales Tax (Approx)',
                    'Total': 'Sale Grand Total' 
                }, inplace=True)
                
                export_df['Quantity'] = pd.to_numeric(export_df['Quantity'], errors='coerce').fillna(0).astype(int)

                export_df.to_excel(file_path, index=False, engine='openpyxl')
                messagebox.showinfo("Success", f"Detailed sales data successfully exported to:\n{file_path}")
            except Exception as e:
                messagebox.showerror("Export Error", f"An error occurred while exporting: {e}")