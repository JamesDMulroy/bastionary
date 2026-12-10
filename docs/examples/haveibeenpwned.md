import haveibeenpwned
import tkinter as tk
from tkinter import messagebox

def check_email_pwned(email):
    return haveibeenpwned.check_pwned(email)

root = tk.Tk()
email_label = tk.Label(root, text="Enter your email:")
email_entry = tk.Entry(root)
check_button = tk.Button(root, text="Check", command=lambda: check_result(email_entry.get()))

def check_result(email):
    if haveibeenpwned.check_pwned(email):
        messagebox.showinfo("Pwned", "Your email has been pwned!")
    else:
        messagebox.showinfo("Not Pwned", "Your email has not been pwned.")

email_label.pack()
email_entry.pack()
check_button.pack()
root.mainloop()
