# main.py
import tkinter as tk
from tkinter import ttk, messagebox
import ttkbootstrap as tb
import hashlib
import database
import datetime
from views import dashboard_view, pos_view, product_view, customer_view, report_view, settings_view, invoice_view, backup_view
from PIL import Image, ImageDraw, ImageTk
import backup_manager

class POSApp(tk.Tk):
    def __init__(self):
        super().__init__()

        self.db_conn = database.create_connection()
        self.load_settings()
        self.run_auto_backup()

        self.ui_scale = 1.0
        self._setup_scaling()
        
        self.style = tb.Style(theme='superhero') # Dark theme base
        
        self.style.configure("Glass.TButton", 
            font=self.get_scaled_font(10), 
            background="#2c3e50", 
            foreground="#ffffff",
            bordercolor="#FF6900",
            focuscolor="#CC5500"
        )
        self.style.map("Glass.TButton",
            background=[('active', '#FF6900'), ('pressed', '#CC5500'), ('selected', '#FF6900')],
            foreground=[('selected', '#ffffff')]
        )
        self.style.configure("Glass.Danger.TButton", 
            font=self.get_scaled_font(10), 
            background="#dc3545", 
            foreground="#ffffff",
            bordercolor="#dc3545",
            focuscolor="#bb2d3b"
        )
        self.style.map("Glass.Danger.TButton",
            background=[('active', '#bb2d3b'), ('pressed', '!focus', '#bb2d3b')]
        )
        
        # --- MODIFIED: Updated Window Title ---
        self.title(f"{self.settings.get('shop_name', 'OmniPOS Pro')} - POS System")
        self.state('zoomed')
        self.minsize(self.get_scaled_size(1200), self.get_scaled_size(720))
        
        self.current_user = None
        self.current_role = None
        self.current_user_id = None
        self.current_user_full_name = None 
        
        self.clock_job_id = None
        self.show_login_screen()

    def _setup_scaling(self):
        try:
            from ctypes import windll
            windll.shcore.SetProcessDpiAwareness(1)
            dpi = self.winfo_fpixels('1i')
            self.ui_scale = dpi / 96.0
        except Exception as e:
            print(f"Error setting up scaling: {e}")
            self.ui_scale = 1.0

    def get_scaled_size(self, base_size):
        return int(base_size * self.ui_scale)

    def get_scaled_font(self, base_size, weight='normal'):
        scaled_size = int(base_size * self.ui_scale)
        return ("Segoe UI", scaled_size, weight)

    def load_settings(self):
        self.settings = {row[0]: row[1] for row in database.execute_sql(self.db_conn, "SELECT key, value FROM settings", fetch='all')}
        self.settings['global_discount_percent'] = float(self.settings.get('global_discount_percent', 0.0))

    def show_login_screen(self):
        if self.clock_job_id:
            self.after_cancel(self.clock_job_id)
            self.clock_job_id = None

        for widget in self.winfo_children():
            widget.destroy()
        # hello
        # --- MODIFIED: Updated Developer Credit ---
        dev_label = ttk.Label(self, text="Developed by Husnain Ahmad © 2026", style="secondary.TLabel", cursor="hand2")
        dev_label.pack(side=tk.BOTTOM, pady=self.get_scaled_size(10))
        dev_label.bind("<Button-1>", lambda e: __import__('webbrowser').open("https://husnainahmad.vercel.app/"))
            
        self.login_frame = ttk.Frame(self, padding=self.get_scaled_size(20))
        self.login_frame.pack(expand=True)
        
        try:
            logo_img = Image.open("assets/logo.webp").resize((self.get_scaled_size(400), self.get_scaled_size(200)), Image.LANCZOS)
            self.logo_photo = ImageTk.PhotoImage(logo_img)
            logo_label = ttk.Label(self.login_frame, image=self.logo_photo)
            logo_label.pack(pady=self.get_scaled_size(20))
        except Exception as e:
            print(f"Login screen logo error: {e}")
            # --- MODIFIED: Updated Fallback Title ---
            ttk.Label(self.login_frame, text=self.settings.get('shop_name', 'OmniPOS Pro'), font=self.get_scaled_font(24, "bold")).pack(pady=self.get_scaled_size(20))

        ttk.Label(self.login_frame, text="User Login", font=self.get_scaled_font(16)).pack()
        ttk.Label(self.login_frame, text="Username").pack(pady=self.get_scaled_size(5))
        self.username_entry = ttk.Entry(self.login_frame, width=30, font=self.get_scaled_font(10))
        self.username_entry.pack(pady=self.get_scaled_size(5)); self.username_entry.focus()
        ttk.Label(self.login_frame, text="Password").pack(pady=self.get_scaled_size(5))
        self.password_entry = ttk.Entry(self.login_frame, show="*", width=30, font=self.get_scaled_font(10))
        self.password_entry.pack(pady=self.get_scaled_size(5))
        ttk.Button(self.login_frame, text="Login", command=self.handle_login, style="success.TButton").pack(pady=self.get_scaled_size(20), ipadx=self.get_scaled_size(10), ipady=self.get_scaled_size(4))
        self.bind('<Return>', lambda event: self.handle_login())

    def handle_login(self):
        username = self.username_entry.get(); password = self.password_entry.get()
        if not username or not password: messagebox.showerror("Login Failed", "Username and password are required."); return
        password_hash = hashlib.sha256(password.encode('utf-8')).hexdigest()
        
        sql = "SELECT id, role, is_active, full_name FROM users WHERE username = ? AND password_hash = ?"
        user_data = database.execute_sql(self.db_conn, sql, (username, password_hash), fetch='one')
        
        if user_data:
            user_id, role, is_active, full_name = user_data
            if not is_active: 
                messagebox.showerror("Login Failed", "This user account is disabled.")
                return
            
            self.current_user_id = user_id
            self.current_role = role
            self.current_user = username
            self.current_user_full_name = full_name
            
            self.show_main_app()
        else: 
            messagebox.showerror("Login Failed", "Invalid username or password.")

    def show_main_app(self):
        self.unbind('<Return>'); [widget.destroy() for widget in self.winfo_children()]
        
        self.main_content_frame = ttk.Frame(self)
        self.status_bar = ttk.Frame(self, style="light.TFrame")
        
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)
        self.main_content_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        self.main_paned_window = ttk.PanedWindow(self.main_content_frame, orient=tk.HORIZONTAL)
        self.main_paned_window.pack(fill=tk.BOTH, expand=True)

        self.setup_navigation_pane(); self.setup_content_pane()
        self.setup_status_bar(); self.show_dashboard()

    def setup_status_bar(self):
        for widget in self.status_bar.winfo_children():
            widget.destroy()
            
        # --- MODIFIED: Updated Developer Credit ---
        dev_label2 = ttk.Label(self.status_bar, text="Developed by Husnain Ahmad © 2026", style="inverse-light.TLabel", padding=(self.get_scaled_size(10), self.get_scaled_size(5)), cursor="hand2")
        dev_label2.pack(side=tk.LEFT)
        dev_label2.bind("<Button-1>", lambda e: __import__('webbrowser').open("https://husnainahmad.vercel.app/"))
        
        self.time_label = ttk.Label(self.status_bar, text="", style="inverse-light.TLabel", padding=(self.get_scaled_size(10), self.get_scaled_size(5))); self.time_label.pack(side=tk.RIGHT)
        self.update_clock()

    def update_clock(self):
        now = datetime.datetime.now().strftime("%I:%M:%S %p - %A, %d %B %Y")
        self.time_label.config(text=now)
        self.clock_job_id = self.after(1000, self.update_clock)

    def setup_navigation_pane(self):
        NAV_WIDTH = self.get_scaled_size(240)
        self.nav_frame = tk.Frame(self.main_paned_window, width=NAV_WIDTH, bg="#1a1a1a") 
        self.nav_frame.pack_propagate(False)
        self.main_paned_window.add(self.nav_frame, weight=0)

        container = tk.Frame(self.nav_frame, bg=self.nav_frame['bg'])
        container.pack(fill=tk.BOTH, expand=True, padx=15, pady=20)
        
        try:
            target_width = self.get_scaled_size(180)
            
            original_image = Image.open("assets/logo.webp")
            original_width, original_height = original_image.size
            
            aspect_ratio = original_height / float(original_width)
            target_height = int(target_width * aspect_ratio)

            resized_image = original_image.resize((target_width, target_height), Image.LANCZOS)
            
            self.logo_photo_sidebar = ImageTk.PhotoImage(resized_image)
            logo_label_sidebar = tk.Label(container, image=self.logo_photo_sidebar, bg="white", borderwidth=0)
            logo_label_sidebar.pack(pady=(10, 30))
        except Exception as e:
            print(f"Sidebar logo error: {e}")
            # --- MODIFIED: Updated Fallback Title ---
            ttk.Label(container, text="OmniPOS Pro", 
                      font=self.get_scaled_font(16, "bold"), 
                      background=self.nav_frame['bg'], 
                      foreground="#FF6900").pack(pady=(20, 30))

        # --- MODIFIED: Updated Button Names ---
        buttons_config = {
            "Dashboard": self.show_dashboard, 
            "Service Terminal": self.show_pos,        # Renamed
            "Services & Products": self.show_products, # Renamed
            "Customers": self.show_customers,       # Renamed
            "Reports": self.show_reports, 
            "Bills & Receipts": self.show_invoices,   # Renamed
            "Backups": self.show_backups,
            "Settings": self.show_settings
        }
        self.nav_buttons = {}
        for name, cmd in buttons_config.items():
            is_admin_only = name in ["Services & Products", "Reports", "Settings", "Bills & Receipts", "Backups"] # Updated names
            if self.current_role == 'Admin' or not is_admin_only:
                btn = ttk.Button(container, text=name, command=cmd, style="Glass.TButton")
                btn.pack(fill=tk.X, pady=4, ipady=8)
                self.nav_buttons[name] = btn
        
        user_info_frame = tk.Frame(container, bg=self.nav_frame['bg'])
        user_info_frame.pack(side=tk.BOTTOM, fill=tk.X, pady=(0, 10))
        ttk.Label(user_info_frame, 
                  text=f"User: {self.current_user} ({self.current_role})", 
                  background=self.nav_frame['bg'], 
                  foreground="#cccccc").pack(anchor=tk.W, pady=5)
        
        ttk.Button(user_info_frame, text="Logout", command=self.show_login_screen, style="Glass.Danger.TButton").pack(fill=tk.X, ipady=8)

    def setup_content_pane(self):
        self.content_frame = ttk.Frame(self.main_paned_window, padding=self.get_scaled_size(10))
        self.main_paned_window.add(self.content_frame, weight=1)
        
        style = ttk.Style()
        style.layout('Main.TNotebook.Tab', [])
        
        self.notebook = ttk.Notebook(self.content_frame, style='Main.TNotebook')
        self.notebook.pack(fill=tk.BOTH, expand=True)

        self.notebook.bind("<<NotebookTabChanged>>", self.on_tab_changed)
        
        self.dashboard_view = dashboard_view.DashboardView(self.notebook, self)
        self.pos_view = pos_view.POSView(self.notebook, self)
        self.customer_view = customer_view.CustomerView(self.notebook, self)
        if self.current_role == 'Admin':
            self.invoice_view = invoice_view.InvoiceView(self.notebook, self)
            self.backup_view = backup_view.BackupView(self.notebook, self)
            self.product_view = product_view.ProductView(self.notebook, self)
            self.report_view = report_view.ReportView(self.notebook, self)
            self.settings_view = settings_view.SettingsView(self.notebook, self)

    def on_tab_changed(self, event):
        if hasattr(self, 'pos_view') and hasattr(self.pos_view, 'cleanup_popups'):
            self.pos_view.cleanup_popups()
        if hasattr(self, 'product_view') and hasattr(self.product_view, 'cleanup_popups'):
            self.product_view.cleanup_popups()

    def select_tab_and_button(self, view, button_name):
        self.notebook.select(view)
        for name, btn in self.nav_buttons.items(): 
            btn.config(style="Glass.TButton")
            btn.state(['!selected'])
        if button_name in self.nav_buttons: 
            self.nav_buttons[button_name].state(['selected'])
        self.status_bar.lift()
            
    # --- MODIFIED: Update function names to match new button names ---
    def show_dashboard(self): 
        if hasattr(self, 'dashboard_view'): self.select_tab_and_button(self.dashboard_view, "Dashboard"); self.dashboard_view.update_stats()
    def show_pos(self): 
        if hasattr(self, 'pos_view'): self.select_tab_and_button(self.pos_view, "Service Terminal") # Renamed button
    def show_products(self): 
        if hasattr(self, 'product_view'): self.select_tab_and_button(self.product_view, "Services & Products") # Renamed button
    def show_customers(self): 
        if hasattr(self, 'customer_view'): self.select_tab_and_button(self.customer_view, "Clients") # Renamed button
    def show_reports(self): 
        if hasattr(self, 'report_view'): 
            self.select_tab_and_button(self.report_view, "Reports")
            self.report_view.refresh_all_reports()
    def show_settings(self): 
        if hasattr(self, 'settings_view'): self.select_tab_and_button(self.settings_view, "Settings")
    def show_invoices(self):
        if hasattr(self, 'invoice_view'): 
            self.select_tab_and_button(self.invoice_view, "Bills & Receipts") # Renamed button
            self.invoice_view.load_invoices()
    def show_backups(self):
        if hasattr(self, 'backup_view'): 
            self.select_tab_and_button(self.backup_view, "Backups")
            self.backup_view.load_backup_list()

    def on_closing(self, force_quit=False):
        if force_quit:
            if self.db_conn: self.db_conn.close()
            self.destroy()
            return
            
        if messagebox.askokcancel("Quit", "Do you want to exit the application?"):
            if self.db_conn: self.db_conn.close()
            self.destroy()

    def run_auto_backup(self):
        schedule = self.settings.get('auto_backup_schedule', 'Daily')
        if schedule == 'Disabled':
            return

        last_backup_str = self.settings.get('last_auto_backup_date', '2000-01-01')
        last_backup_date = datetime.datetime.strptime(last_backup_str, '%Y-%m-%d').date()
        today = datetime.date.today()
        
        days_since_last_backup = (today - last_backup_date).days

        should_backup = False
        if schedule == 'Daily' and days_since_last_backup >= 1:
            should_backup = True
        elif schedule == 'Weekly' and days_since_last_backup >= 7:
            should_backup = True
        elif schedule == 'Monthly' and days_since_last_backup >= 30:
            should_backup = True
            
        if should_backup:
            print("Running automatic backup...")
            if backup_manager.create_backup(prefix="auto"):
                today_str = today.strftime('%Y-%m-%d')
                database.execute_sql(self.db_conn,
                                     "INSERT OR REPLACE INTO settings (key, value) VALUES ('last_auto_backup_date', ?)",
                                     (today_str,))
                print("Automatic backup successful.")

if __name__ == "__main__":
    database.setup_database()
    app = POSApp()
    app.protocol("WM_DELETE_WINDOW", app.on_closing)
    app.mainloop()