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

    def build_header(self, title, subtitle):
        header = tk.Frame(self, bg=COLORS["panel"], height=72)
        header.pack(side=tk.TOP, fill=tk.X)
        header.pack_propagate(False)

        tk.Label(header, text=title, fg=COLORS["text"], bg=COLORS["panel"], font=("Segoe UI", 15, "bold")).pack(anchor="w", padx=24, pady=(13, 0))
        tk.Label(header, text=subtitle, fg=COLORS["muted"], bg=COLORS["panel"], font=("Segoe UI", 9)).pack(anchor="w", padx=24, pady=(2, 0))

    def create_toolbar(self, parent, add_cmd=None, edit_cmd=None, delete_cmd=None, refresh_cmd=None):
        toolbar = tk.Frame(parent, bg=COLORS["bg"], pady=10)
        toolbar.pack(fill=tk.X)
        
        # Giả sử chúng ta lưu quyền người dùng vào app.user_role
        user_role = getattr(self.master.master, 'user_role', 'Quản trị viên')

        if add_cmd:
            tk.Button(toolbar, text="+ Thêm", command=add_cmd, bg=COLORS["purple"], fg="#ffffff", relief=tk.FLAT, padx=15, pady=7, font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT, padx=5)
        
        if edit_cmd:
            tk.Button(toolbar, text="✎ Sửa", command=edit_cmd, bg="#2d2f45", fg="#ffffff", relief=tk.FLAT, padx=15, pady=7, font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT, padx=5)

        # CHỈ HIỂN THỊ NÚT XOÁ NẾU LÀ ADMIN
        if delete_cmd and user_role == 'Quản trị viên':
            tk.Button(toolbar, text="🗑 Xoá", command=delete_cmd, bg="#ef4444", fg="#ffffff", relief=tk.FLAT, padx=15, pady=7, font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT, padx=5)

        if refresh_cmd:
            tk.Button(toolbar, text="🔄 Làm mới", command=refresh_cmd, bg="#2d2f45", fg="#ffffff", relief=tk.FLAT, padx=15, pady=7, font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT, padx=5)

        # Phần tìm kiếm giữ nguyên...
        search_var = tk.StringVar()
        search_entry = tk.Entry(toolbar, textvariable=search_var, bg="#15172a", fg="#ffffff", relief=tk.FLAT, font=("Segoe UI", 10))
        search_entry.pack(side=tk.RIGHT, padx=5, ipady=5)
        tk.Label(toolbar, text="Tìm kiếm: ", bg=COLORS["bg"], fg=COLORS["muted"]).pack(side=tk.RIGHT)
        
        return search_var, search_entry

    def action_button(self, parent, text, command, bg):
        return tk.Button(parent, text=text, command=command, bg=bg, fg="#ffffff", relief=tk.FLAT, font=("Segoe UI", 9, "bold"), padx=14, pady=8, activebackground=COLORS["purple2"], activeforeground="#ffffff")

    def create_tree(self, parent, columns):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview", background="#111326", foreground="#e8e8f5", fieldbackground="#111326", rowheight=32, bordercolor="#2c3155", borderwidth=0, font=("Segoe UI", 9))
        style.configure("Treeview.Heading", background="#202440", foreground="#ffffff", font=("Segoe UI", 9, "bold"), borderwidth=0)
        style.map("Treeview", background=[("selected", "#5620d8")])

        frame = tk.Frame(parent, bg=COLORS["panel"])
        frame.pack(fill=tk.BOTH, expand=True)

        tree = ttk.Treeview(frame, columns=columns, show="headings")
        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        scroll = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        tree.configure(yscrollcommand=scroll.set)

        for col in columns:
            tree.heading(col, text=col)
            tree.column(col, anchor="center", width=120)
        return tree

    def get_selected_id(self, tree):
        selected = tree.selection()
        if not selected:
            messagebox.showwarning("Thông báo", "Vui lòng chọn một dòng.")
            return None
        return tree.item(selected[0], "values")[0]