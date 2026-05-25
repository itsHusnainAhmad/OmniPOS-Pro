# backup_manager.py
import os
import shutil
import datetime
import sqlite3
from tkinter import messagebox

BACKUP_DIR = "backups"
DB_FILE = "pos_database.db"

def ensure_backup_dir_exists():
    if not os.path.exists(BACKUP_DIR):
        os.makedirs(BACKUP_DIR)

def get_backup_list(search_term="", backup_type="All"):
    ensure_backup_dir_exists()
    all_backups = []
    for filename in os.listdir(BACKUP_DIR):
        if filename.endswith(".db"):
            filepath = os.path.join(BACKUP_DIR, filename)
            try:
                stat = os.stat(filepath)
                size_mb = stat.st_size / (1024 * 1024)
                creation_time = datetime.datetime.fromtimestamp(stat.st_ctime)
                all_backups.append({
                    "filename": filename,
                    "date": creation_time.strftime("%d-%b-%Y %I:%M %p"),
                    "size_mb": f"{size_mb:.2f} MB"
                })
            except Exception as e:
                print(f"Could not read backup file stats for {filename}: {e}")
    
    # Filter the list based on search and type
    filtered_backups = []
    for backup in all_backups:
        matches_search = True
        if search_term:
            matches_search = search_term.lower() in backup['filename'].lower()

        matches_type = True
        if backup_type != "All":
            if backup_type == "Manual" and not backup['filename'].startswith('manual_'):
                matches_type = False
            if backup_type == "Auto" and not backup['filename'].startswith('auto_'):
                matches_type = False
        
        if matches_search and matches_type:
            filtered_backups.append(backup)

    filtered_backups.sort(key=lambda x: datetime.datetime.strptime(x['date'], "%d-%b-%Y %I:%M %p"), reverse=True)
    return filtered_backups

def create_backup(prefix="manual"):
    ensure_backup_dir_exists()
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    backup_filename = f"{prefix}_backup_{timestamp}.db"
    backup_filepath = os.path.join(BACKUP_DIR, backup_filename)
    
    try:
        shutil.copy2(DB_FILE, backup_filepath)
        print(f"Successfully created backup: {backup_filepath}")
        return True
    except Exception as e:
        messagebox.showerror("Backup Failed", f"Could not create backup:\n{e}")
        return False

def restore_backup(filename, app_instance):
    backup_filepath = os.path.join(BACKUP_DIR, filename)
    if not os.path.exists(backup_filepath):
        messagebox.showerror("Error", "Selected backup file does not exist.")
        return

    if not messagebox.askyesno("ARE YOU SURE?", 
        "Restoring a backup will ERASE ALL CURRENT DATA (sales, products, etc.) that was created after this backup was made.\n\nThis action CANNOT be undone.\n\nAre you absolutely sure you want to continue?"):
        return

    if not messagebox.askyesno("FINAL CONFIRMATION",
        f"You are about to restore from:\n{filename}\n\nAll current data will be permanently overwritten. Proceed?"):
        return

    try:
        app_instance.db_conn.close()
        shutil.copy2(backup_filepath, DB_FILE)
        messagebox.showinfo("Restore Successful", "Database has been restored successfully.\nThe application will now restart.")
        app_instance.on_closing(force_quit=True)
        os.startfile(__file__.replace("backup_manager.py", "main.py"))
    except Exception as e:
        messagebox.showerror("Restore Failed", f"An error occurred during restore:\n{e}\nPlease restart the application manually.")

def delete_backup(filename):
    backup_filepath = os.path.join(BACKUP_DIR, filename)
    if not os.path.exists(backup_filepath):
        messagebox.showerror("Error", "Selected backup file does not exist.")
        return False
    
    if messagebox.askyesno("Confirm Deletion", f"Are you sure you want to permanently delete this backup file?\n\n{filename}"):
        try:
            os.remove(backup_filepath)
            return True
        except Exception as e:
            messagebox.showerror("Delete Failed", f"Could not delete file:\n{e}")
            return False
    return False

def rename_backup(old_filename, new_filename):
    if not new_filename.endswith(".db"):
        new_filename += ".db"
        
    old_filepath = os.path.join(BACKUP_DIR, old_filename)
    new_filepath = os.path.join(BACKUP_DIR, new_filename)

    if not os.path.exists(old_filepath):
        messagebox.showerror("Error", "Original file not found.")
        return False
    if os.path.exists(new_filepath):
        messagebox.showerror("Error", "A backup with the new name already exists.")
        return False
        
    try:
        os.rename(old_filepath, new_filepath)
        return True
    except Exception as e:
        messagebox.showerror("Rename Failed", f"Could not rename file:\n{e}")
        return False

def export_backup(filename, export_path):
    source_filepath = os.path.join(BACKUP_DIR, filename)
    destination_filepath = os.path.join(export_path, filename)
    try:
        shutil.copy2(source_filepath, destination_filepath)
        messagebox.showinfo("Export Successful", f"Backup successfully exported to:\n{export_path}")
    except Exception as e:
        messagebox.showerror("Export Failed", f"Could not export file:\n{e}")