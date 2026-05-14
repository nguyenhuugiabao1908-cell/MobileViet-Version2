import tkinter as tk
from tkinter import ttk


class BaseForm:
    BG = "#111326"
    ENTRY_BG = "#0f1020"
    LABEL_FG = "#a7abc3"
    TEXT_FG = "#ffffff"
    BUTTON_BG = "#6f2cff"

    def __init__(self, root, title, db, on_success=None):
        self.root = root
        self.db = db
        self.on_success = on_success
        self.fields = {}
        self.widgets = {}

        self.win = tk.Toplevel(root)
        self.win.title(title)
        self.win.geometry("470x560")
        self.win.configure(bg=self.BG)
        self.win.resizable(False, False)
        self.win.grab_set()
        self.win.transient(root)

        self.build_header(title)
        self.build_body()

    # ==========================================================
    # UI
    # ==========================================================

    def build_header(self, title):
        tk.Label(
            self.win,
            text=title,
            bg=self.BG,
            fg=self.TEXT_FG,
            font=("Segoe UI", 15, "bold")
        ).pack(anchor="w", padx=24, pady=(20, 10))

    def build_body(self):
        self.body = tk.Frame(self.win, bg=self.BG)
        self.body.pack(fill=tk.BOTH, expand=True, padx=24, pady=10)

    def add_label(self, label):
        tk.Label(
            self.body,
            text=label,
            bg=self.BG,
            fg=self.LABEL_FG,
            font=("Segoe UI", 9)
        ).pack(anchor="w", pady=(8, 3))

    def add_field(self, label, key, value=""):
        self.add_label(label)

        var = tk.StringVar(value=value)

        entry = tk.Entry(
            self.body,
            textvariable=var,
            bg=self.ENTRY_BG,
            fg=self.TEXT_FG,
            insertbackground=self.TEXT_FG,
            relief=tk.FLAT,
            font=("Segoe UI", 10)
        )
        entry.pack(fill=tk.X, ipady=8)

        self.fields[key] = var
        self.widgets[key] = entry

        if len(self.fields) == 1:
            entry.focus_set()

        return entry

    def add_select(self, label, key, options, value=""):
        self.add_label(label)

        options = list(options) if options else [""]
        default_value = value if value else options[0]

        var = tk.StringVar(value=default_value)

        combo = ttk.Combobox(
            self.body,
            textvariable=var,
            values=options,
            state="readonly",
            font=("Segoe UI", 10)
        )
        combo.pack(fill=tk.X, ipady=5)

        self.fields[key] = var
        self.widgets[key] = combo

        if len(self.fields) == 1:
            combo.focus_set()

        return combo

    def add_save_button(self, command):
        self.save_command = command

        button = tk.Button(
            self.win,
            text="💾 Lưu",
            command=command,
            bg=self.BUTTON_BG,
            fg=self.TEXT_FG,
            activebackground="#5b21d9",
            activeforeground=self.TEXT_FG,
            relief=tk.FLAT,
            font=("Segoe UI", 10, "bold"),
            pady=10,
            cursor="hand2"
        )
        button.pack(fill=tk.X, padx=24, pady=20)

        self.widgets["save_button"] = button
        self.bind_enter_to_save(command)

        return button

    def bind_enter_to_save(self, command):
        def enter_save(event=None):
            command()
            return "break"

        try:
            self.win.bind("<Return>", enter_save)
            self.win.bind("<KP_Enter>", enter_save)
        except Exception:
            pass

        for widget in self.widgets.values():
            try:
                widget.bind("<Return>", enter_save)
                widget.bind("<KP_Enter>", enter_save)
            except Exception:
                pass

    # ==========================================================
    # DATA
    # ==========================================================

    def values(self):
        return {
            key: var.get().strip()
            for key, var in self.fields.items()
        }

    def get_widget(self, key):
        return self.widgets.get(key)

    def success(self):
        if self.on_success:
            self.on_success()

        self.win.destroy()