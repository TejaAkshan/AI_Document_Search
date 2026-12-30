import fitz
import tkinter as tk
from tkinter import filedialog, messagebox
import os
import subprocess
import sys
import winreg
import webbrowser
from urllib.parse import quote

def open_pdf_at_page(pdf_path, page_number): # This function opens a specific page in the given PDF.
    """
    Open a PDF at a requested page using the system's default PDF viewer.
    """
    if not os.path.isfile(pdf_path): # Checks if the PDF file exists. If it doesn't, it displays an error message.
        messagebox.showerror(
            "PDF Not Found", 
            "The selected PDF file could not be found."
        )
        return
    pdf = fitz.open(pdf_path)
    total_pages = len(pdf)
    pdf.close()

    if page_number < 1 or page_number > total_pages: # If the page entered is less than one of exceeds the total number of pages, then it displays an error.
        messagebox.showerror(
            "Invalid Page Number",
            f"Please enter a page number between 1 and {total_pages}.",
        )
        return

    acrobat_path = find_acrobat()

    if acrobat_path is None:
        messagebox.showerror(
            "Adobe Acrobat Not Found",
            "Adobe Acrobat Reader is not installed on this system.",
        )
        return

    try:
        subprocess.Popen([acrobat_path, f"/A", f"page={page_number}", pdf_path]) # This line uses the subprocess module which is essentially Python trying to open Adobe Acobat and opening the specified PDF page.
    except Exception as error: # This line catches any errors that may occur while trying to open the PDF and displays an error message.
        messagebox.showerror(
            "Error Opening PDF",
            f"An error occurred while trying to open the PDF: {error}",
        )
        return
    

def find_acrobat():
    registry_paths = [
        r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\Acrobat.exe",
        r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\AcroRd32.exe",
    ] # This checks the Windows registry for the paths to find Adobe Acrobat. Windows Registry maintains a list of applications that are installed, their locations, file locations and system configurations and all.

    for registry_path in registry_paths:
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, registry_path) as key: # winreg is a module that allows us to access the windows registry. HKEY_LOCAL_MACHINE is a large registry that contains machine-wide configuration information. Openkey tryies to open that Registry location. 
                acrobat_path, _ = winreg.QueryValueEx(key, "")
                if os.path.isfile(acrobat_path):
                    return acrobat_path
        except FileNotFoundError:
            continue
    return None


def choose_pdf():
    pdf_path = filedialog.askopenfilename(
        title = "Select a PDF file",
        filetypes = [("PDF files", "*.pdf")]
    )

    if pdf_path:
        pdf_path_var.set(pdf_path)
        status_label.config(
            text = f"Selected: {os.path.basename(pdf_path)}"
        )

def open_selected_pdf():
    pdf_path = pdf_path_var.get().strip()

    if not pdf_path:
        messagebox.showwarning(
            "No PDF Selected", 
            "Please select a PDF file first."
        )
        return

    try:
        page_number = int(page_entry.get().strip())
    except ValueError:
        messagebox.showerror(
            "Invalid Page Number", 
            "Please enter a valid page number."
        )
        return

    open_pdf_at_page(pdf_path, page_number)

root = tk.Tk() # This creates the main window for the GUI application using Tkinter. Tkinter is a standard GUI library for Python that allows developers to create graphical user interfaces.
root.title("PDF Page Navigation Test") # This sets the title of the main window to "PDF Page Navigation Test".
root.geometry("650x230") # This sets the size of the main window to 650 pixels wide and 230 pixels tall.

pdf_path_var = tk.StringVar()

tk.Label(
    root,
    text = "PDF Page Navigation",
    font = ("Helvetica", 18, "bold")).pack(pady = 12) # .pack() is a geometry manager in Tkinter that organizes widgets in blocks before placing them in the parent widget. pady adds vertical padding around the widget.

tk.Button(
    root,
    text = "Select PDF",
    command = choose_pdf).pack()

status_label = tk.Label(
    root,
    text = "No PDF selected")
status_label.pack(pady = 6)

page_entry = tk.Entry(
    root,
    width = 12)
page_entry.pack(pady = 4)

tk.Button(
    root,
    text = "Open PDF at Page",
    command = open_selected_pdf).pack(pady = 8)

root.mainloop()