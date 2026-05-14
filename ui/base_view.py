import tkinter as tk
from tkinter import ttk, messagebox

from ui.theme import COLORS


class BaseView(tk.Frame):
    def __init__(self, parent, db, title, subtitle, ai=None):
        super().__init__(parent, bg=COLORS["bg"])

        self.db = db
        self.ai = ai

        self.pack(fill=tk.BOTH, expand=True)

        self.build_header(title, subtitle)

        self.content = tk.Frame(self, bg=COLORS["bg"])
        self.content.pack(fill=tk.BOTH, expand=True, padx=18, pady=14)

    # ==========================================================
    # HEADER
    # ==========================================================

    def build_header(self, title, subtitle):
        header = tk.Frame(
            self,
            bg=COLORS["panel"],
            height=72
        )
        header.pack(side=tk.TOP, fill=tk.X)
        header.pack_propagate(False)

        tk.Label(
            header,
            text=title,
            fg=COLORS["text"],
            bg=COLORS["panel"],
            font=("Segoe UI", 15, "bold")
        ).pack(anchor="w", padx=24, pady=(13, 0))

        tk.Label(
            header,
            text=subtitle,
            fg=COLORS["muted"],
            bg=COLORS["panel"],
            font=("Segoe UI", 9)
        ).pack(anchor="w", padx=24, pady=(2, 0))

    # ==========================================================
    # TOOLBAR
    # ==========================================================

    def create_toolbar(
        self,
        parent,
        add_cmd=None,
        edit_cmd=None,
        delete_cmd=None,
        refresh_cmd=None
    ):
        toolbar = tk.Frame(parent, bg=COLORS["bg"], pady=10)
        toolbar.pack(fill=tk.X)

        user_role = self.get_current_role()

        if add_cmd:
            self.create_toolbar_button(
                toolbar,
                "+ Thêm",
                add_cmd,
                COLORS["purple"]
            )

        if edit_cmd:
            self.create_toolbar_button(
                toolbar,
                "✎ Sửa",
                edit_cmd,
                "#2d2f45"
            )

        if delete_cmd and user_role == "Quản trị viên":
            self.create_toolbar_button(
                toolbar,
                "🗑 Xoá",
                delete_cmd,
                "#ef4444"
            )

        if refresh_cmd:
            self.create_toolbar_button(
                toolbar,
                "🔄 Làm mới",
                refresh_cmd,
                "#2d2f45"
            )

        search_var = tk.StringVar()

        search_entry = tk.Entry(
            toolbar,
            textvariable=search_var,
            bg="#15172a",
            fg="#ffffff",
            insertbackground="#ffffff",
            relief=tk.FLAT,
            font=("Segoe UI", 10)
        )
        search_entry.pack(side=tk.RIGHT, padx=5, ipady=5)

        tk.Label(
            toolbar,
            text="Tìm kiếm:",
            bg=COLORS["bg"],
            fg=COLORS["muted"],
            font=("Segoe UI", 9)
        ).pack(side=tk.RIGHT)

        toolbar.search_entry = search_entry

        return search_var, toolbar

    def create_toolbar_button(self, parent, text, command, bg):
        button = tk.Button(
            parent,
            text=text,
            command=command,
            bg=bg,
            fg="#ffffff",
            activebackground=COLORS.get("purple2", COLORS["purple"]),
            activeforeground="#ffffff",
            relief=tk.FLAT,
            padx=15,
            pady=7,
            font=("Segoe UI", 9, "bold"),
            cursor="hand2"
        )
        button.pack(side=tk.LEFT, padx=5)
        return button

    def get_current_role(self):
        root = self.winfo_toplevel()
        return getattr(root, "user_role", "Quản trị viên")

    # ==========================================================
    # BUTTON / TREE
    # ==========================================================

    def action_button(self, parent, text, command, bg):
        return tk.Button(
            parent,
            text=text,
            command=command,
            bg=bg,
            fg="#ffffff",
            activebackground=COLORS.get("purple2", COLORS["purple"]),
            activeforeground="#ffffff",
            relief=tk.FLAT,
            font=("Segoe UI", 9, "bold"),
            padx=14,
            pady=8,
            cursor="hand2"
        )

    def create_tree(self, parent, columns):
        self.configure_tree_style()

        frame = tk.Frame(parent, bg=COLORS["panel"])
        frame.pack(fill=tk.BOTH, expand=True)

        tree = ttk.Treeview(
            frame,
            columns=columns,
            show="headings"
        )
        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        scroll = ttk.Scrollbar(
            frame,
            orient="vertical",
            command=tree.yview
        )
        scroll.pack(side=tk.RIGHT, fill=tk.Y)

        tree.configure(yscrollcommand=scroll.set)

        for column in columns:
            tree.heading(column, text=column)
            tree.column(column, anchor="center", width=120)

        return tree

    def configure_tree_style(self):
        style = ttk.Style()
        style.theme_use("clam")

        style.configure(
            "Treeview",
            background="#111326",
            foreground="#e8e8f5",
            fieldbackground="#111326",
            rowheight=32,
            bordercolor="#2c3155",
            borderwidth=0,
            font=("Segoe UI", 9)
        )

        style.configure(
            "Treeview.Heading",
            background="#202440",
            foreground="#ffffff",
            font=("Segoe UI", 9, "bold"),
            borderwidth=0
        )

        style.map(
            "Treeview",
            background=[("selected", "#5620d8")]
        )

    # ==========================================================
    # HELPERS
    # ==========================================================

    def get_selected_id(self, tree):
        selected = tree.selection()

        if not selected:
            messagebox.showwarning("Thông báo", "Vui lòng chọn một dòng.")
            return None

        values = tree.item(selected[0], "values")

        if not values:
            messagebox.showwarning("Thông báo", "Dòng được chọn không hợp lệ.")
            return None

        return values[0]