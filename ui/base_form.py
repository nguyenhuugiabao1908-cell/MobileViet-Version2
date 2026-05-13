import tkinter as tk
from tkinter import ttk

class BaseForm:
    def __init__(self, root, title, db, on_success=None):
        self.db = db
        self.on_success = on_success
        self.win = tk.Toplevel(root)
        self.win.title(title)
        self.win.geometry("470x560")
        self.win.configure(bg="#111326")
        self.win.resizable(False, False)
        self.win.grab_set()
        self.fields = {}

        tk.Label(self.win, text=title, bg="#111326", fg="#ffffff", font=("Segoe UI", 15, "bold")).pack(anchor="w", padx=24, pady=(20, 10))
        self.body = tk.Frame(self.win, bg="#111326")
        self.body.pack(fill=tk.BOTH, expand=True, padx=24, pady=10)

    def add_field(self, label, key, value=""):
        tk.Label(self.body, text=label, bg="#111326", fg="#a7abc3", font=("Segoe UI", 9)).pack(anchor="w", pady=(8, 3))
        var = tk.StringVar(value=value)
        ent = tk.Entry(self.body, textvariable=var, bg="#0f1020", fg="#ffffff", insertbackground="#ffffff", relief=tk.FLAT, font=("Segoe UI", 10))
        ent.pack(fill=tk.X, ipady=8)
        self.fields[key] = var

    def add_select(self, label, key, options, value=""):
        tk.Label(self.body, text=label, bg="#111326", fg="#a7abc3", font=("Segoe UI", 9)).pack(anchor="w", pady=(8, 3))
        var = tk.StringVar(value=value or options[0])
        combo = ttk.Combobox(self.body, textvariable=var, values=options, state="readonly")
        combo.pack(fill=tk.X, ipady=5)
        self.fields[key] = var

    def add_save_button(self, command):
        tk.Button(self.win, text="💾 Lưu", command=command, bg="#6f2cff", fg="#ffffff", relief=tk.FLAT, font=("Segoe UI", 10, "bold"), pady=10).pack(fill=tk.X, padx=24, pady=20)

    def values(self):
        return {k: v.get().strip() for k, v in self.fields.items()}

    def success(self):
        if self.on_success:
            self.on_success()
        self.win.destroy()