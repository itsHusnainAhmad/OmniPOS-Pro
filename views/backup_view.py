# views/backup_view.py
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog
import database
import backup_manager 
import os
import webbrowser

class BackupView(ttk.Frame):
    def __init__(self, parent, app_instance):
        super().__init__(parent)
        self.parent = parent
        self.app = app_instance
        self.db_conn = self.app.db_conn

        self.parent.add(self, text="Backups")
        
        self._create_widgets()
        self.load_backup_list()

    def _create_widgets(self):
        main_frame = ttk.Frame(self, padding=self.app.get_scaled_size(15))
        main_frame.pack(fill=tk.BOTH, expand=True)
        main_frame.rowconfigure(2, weight=1)
        main_frame.columnconfigure(0, weight=1)

        header_frame = ttk.Frame(main_frame)
        header_frame.grid(row=0, column=0, sticky="ew", pady=(0, self.app.get_scaled_size(15)))
        ttk.Label(header_frame, text="Database Backup & Restore", font=self.app.get_scaled_font(16, "bold")).pack(side="left")

        controls_frame = ttk.LabelFrame(main_frame, text="Controls & Settings", padding=self.app.get_scaled_size(15))
        controls_frame.grid(row=1, column=0, sticky="ew", pady=(0, 15))
        controls_frame.columnconfigure(1, weight=1)

        ttk.Label(controls_frame, text="Search by Name:").grid(row=0, column=0, padx=(0, 10), sticky="w")
        self.search_entry = ttk.Entry(controls_frame)
        self.search_entry.grid(row=0, column=1, sticky="ew", padx=(0, 20))
        self.search_entry.bind("<Return>", self.load_backup_list)

        ttk.Label(controls_frame, text="Filter by Type:").grid(row=0, column=2, padx=(0, 10), sticky="w")
        self.filter_var = tk.StringVar(value="All")
        filter_combo = ttk.Combobox(controls_frame, textvariable=self.filter_var, values=["All", "Manual", "Auto"], state="readonly")
        filter_combo.grid(row=0, column=3, padx=(0, 20))
        filter_combo.bind("<<ComboboxSelected>>", self.load_backup_list)
        
        ttk.Label(controls_frame, text="Auto-Backup Schedule:").grid(row=1, column=0, padx=(0, 10), pady=(10, 0), sticky="w")
        self.auto_backup_var = tk.StringVar(value=self.app.settings.get('auto_backup_schedule', 'Daily'))
        auto_backup_combo = ttk.Combobox(controls_frame, textvariable=self.auto_backup_var, 
                                         values=["Disabled", "Daily", "Weekly", "Monthly"], state="readonly")
        auto_backup_combo.grid(row=1, column=1, sticky="ew", padx=(0, 20), pady=(10, 0))
        auto_backup_combo.bind("<<ComboboxSelected>>", self.save_auto_backup_setting)

        backup_list_frame = ttk.LabelFrame(main_frame, text="Available Backups", padding=self.app.get_scaled_size(15))
        backup_list_frame.grid(row=2, column=0, sticky="nsew")
        backup_list_frame.columnconfigure(0, weight=1)
        backup_list_frame.rowconfigure(0, weight=1)

        cols = ("filename", "date", "size")
        self.backup_tree = ttk.Treeview(backup_list_frame, columns=cols, show="headings", style="primary.Treeview")
        self.backup_tree.heading("filename", text="Backup File Name"); self.backup_tree.heading("date", text="Date Created"); self.backup_tree.heading("size", text="File Size")
        self.backup_tree.column("filename", width=self.app.get_scaled_size(350)); self.backup_tree.column("date", width=self.app.get_scaled_size(200)); self.backup_tree.column("size", width=self.app.get_scaled_size(100), anchor="e")

        scrollbar = ttk.Scrollbar(backup_list_frame, orient="vertical", command=self.backup_tree.yview)
        self.backup_tree.configure(yscroll=scrollbar.set)
        self.backup_tree.grid(row=0, column=0, sticky="nsew"); scrollbar.grid(row=0, column=1, sticky="ns")

        action_frame = ttk.Frame(main_frame)
        action_frame.grid(row=3, column=0, sticky="ew", pady=(15, 0))
        
        btn_padding = self.app.get_scaled_size(8)
        ttk.Button(action_frame, text="Create New Backup", command=self.create_new_backup, style="primary.TButton", padding=(btn_padding, btn_padding)).pack(side="left", padx=(0, 5))
        ttk.Button(action_frame, text="Restore Selected", command=self.restore_selected_backup, style="danger.TButton", padding=(btn_padding, btn_padding)).pack(side="left", padx=(0, 5))
        ttk.Button(action_frame, text="Export Selected", command=self.export_selected_backup, style="info.TButton", padding=(btn_padding, btn_padding)).pack(side="left", padx=(0, 5))
        ttk.Button(action_frame, text="Rename Selected", command=self.rename_selected_backup, style="secondary.TButton", padding=(btn_padding, btn_padding)).pack(side="left", padx=(0, 5))
        ttk.Button(action_frame, text="Delete Selected", command=self.delete_selected_backup, style="danger.Outline.TButton", padding=(btn_padding, btn_padding)).pack(side="right")
        
    def load_backup_list(self, event=None):
        for i in self.backup_tree.get_children():
            self.backup_tree.delete(i)
        
        search_term = self.search_entry.get()
        backup_type = self.filter_var.get()
        
        backups = backup_manager.get_backup_list(search_term, backup_type)
        for backup in backups:
            self.backup_tree.insert("", "end", values=(backup['filename'], backup['date'], backup['size_mb']))

    def save_auto_backup_setting(self, event=None):
        new_schedule = self.auto_backup_var.get()
        database.execute_sql(self.db_conn, 
                             "INSERT OR REPLACE INTO settings (key, value) VALUES ('auto_backup_schedule', ?)",
                             (new_schedule,))
        self.app.settings['auto_backup_schedule'] = new_schedule
        messagebox.showinfo("Settings Saved", f"Auto-backup schedule set to '{new_schedule}'. Changes will apply on next restart.")
        
    def get_selected_backup(self):
        selected_items = self.backup_tree.selection()
        if not selected_items:
            messagebox.showwarning("No Selection", "Please select a backup file from the list.")
            return None
        return self.backup_tree.item(selected_items[0])['values'][0]

    def create_new_backup(self):
        if backup_manager.create_backup():
            messagebox.showinfo("Success", "Manual backup created successfully.")
            self.load_backup_list()

    def restore_selected_backup(self):
        filename = self.get_selected_backup()
        if filename:
            backup_manager.restore_backup(filename, self.app)

    def delete_selected_backup(self):
        filename = self.get_selected_backup()
        if filename:
            if backup_manager.delete_backup(filename):
                self.load_backup_list()

    def rename_selected_backup(self):
        old_filename = self.get_selected_backup()
        if old_filename:
            new_filename = simpledialog.askstring("Rename Backup", "Enter new name for the backup:", initialvalue=old_filename.replace(".db", ""), parent=self)
            if new_filename:
                if backup_manager.rename_backup(old_filename, new_filename):
                    self.load_backup_list()

    def export_selected_backup(self):
        filename = self.get_selected_backup()
        if filename:
            export_path = filedialog.askdirectory(title="Select Folder to Export Backup")
            if export_path:
                backup_manager.export_backup(filename, export_path)