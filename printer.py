# printer.py
import os
import subprocess
from tkinter import messagebox

def print_receipt(filepath):
    """
    Prints a PDF file silently and directly to the specified printer
    using the SumatraPDF command-line interface. This is a very reliable method.
    """
    try:
        # --- IMPORTANT ---
        # The name of your thermal printer as it appears in Windows.
        printer_name = "POS80 Printer"
        
        # The path to the SumatraPDF executable you placed in your project folder.
        sumatra_path = os.path.abspath("SumatraPDF.exe")
        
        # The path to the PDF receipt you want to print.
        pdf_path = os.path.abspath(filepath)

        if not os.path.exists(sumatra_path):
            messagebox.showerror("Printing Error", "SumatraPDF.exe was not found in the project folder.")
            return

        if not os.path.exists(pdf_path):
            messagebox.showerror("File Not Found", f"The receipt file could not be found at:\n{pdf_path}")
            return

        # This is the command that will be run in the background.
        # It tells SumatraPDF to print a specific file to a specific printer and then close.
        command = [
            sumatra_path,
            "-print-to", printer_name,
            "-silent",
            "-exit-when-done",
            pdf_path
        ]
        
        print(f"Executing command: {' '.join(command)}")
        
        # Run the command silently without opening a console window.
        subprocess.run(command, check=True, creationflags=subprocess.CREATE_NO_WINDOW)
        
        print(f"Successfully sent '{pdf_path}' to printer '{printer_name}' via SumatraPDF.")

    except FileNotFoundError:
        messagebox.showerror("Printing Error", "SumatraPDF.exe was not found. Please make sure it is in the same folder as main.py.")
    except subprocess.CalledProcessError as e:
        messagebox.showerror("Printing Failed", f"SumatraPDF returned an error:\n{e}")
    except Exception as e:
        messagebox.showerror("An Error Occurred", f"An unexpected error occurred during printing:\n{e}")