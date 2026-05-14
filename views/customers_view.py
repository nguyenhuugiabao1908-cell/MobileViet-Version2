import tkinter as tk
from tkinter import messagebox, ttk

from ui.base_view import BaseView
from forms.customer_form import CustomerForm


class CustomersView(BaseView):
    LEVELS = ["Tất cả", "Thường", "Bạc", "Vàng", "Kim cương"]

    def __init__(self, parent, db, ai=None):
        super().__init__(
            parent,
            db,
            "👥 Quản lý khách hàng",
            "Lưu thông tin khách mua thiết bị, bảo hành và công nợ",
            ai
        )

        self.customer_id_map = {}

        self.search_var, self.toolbar = self.create_toolbar(
            self.content,
            add_cmd=self.add_item,
            edit_cmd=self.edit_item,
            delete_cmd=self.delete_item,
            refresh_cmd=self.load_data
        )

        self.build_filter_bar()
        self.build_table()

        self.search_var.trace_add("write", lambda *_: self.load_data())
        self.level_filter.trace_add("write", lambda *_: self.load_data())

        self.load_data()

    # ==========================================================
    # UI
    # ==========================================================

    def build_filter_bar(self):
        filter_frame = tk.Frame(self.content, bg="#0d0e18")
        filter_frame.pack(fill=tk.X, padx=20, pady=(0, 8))

        tk.Label(
            filter_frame,
            text="Hạng khách:",
            bg="#0d0e18",
            fg="#a7abc3",
            font=("Segoe UI", 9, "bold")
        ).pack(side=tk.LEFT, padx=(0, 5))

        self.level_filter = tk.StringVar(value="Tất cả")

        self.level_cb = ttk.Combobox(
            filter_frame,
            textvariable=self.level_filter,
            values=self.LEVELS,
            state="readonly",
            width=18,
            font=("Segoe UI", 9)
        )
        self.level_cb.pack(side=tk.LEFT, padx=(0, 15))

        tk.Button(
            filter_frame,
            text="🔄 Xóa lọc",
            command=self.clear_filters,
            bg="#374151",
            fg="white",
            bd=0,
            padx=12,
            pady=4,
            font=("Segoe UI", 9, "bold"),
            cursor="hand2"
        ).pack(side=tk.LEFT)

    def build_table(self):
        self.tree = self.create_tree(
            self.content,
            (
                "STT",
                "Họ tên",
                "SĐT",
                "Email",
                "Địa chỉ",
                "Hạng khách hàng",
                "Ngày tạo"
            )
        )

        columns = {
            "STT": (60, False, "center"),
            "Họ tên": (200, True, "w"),
            "SĐT": (120, False, "center"),
            "Email": (200, True, "w"),
            "Địa chỉ": (250, True, "w"),
            "Hạng khách hàng": (130, False, "center"),
            "Ngày tạo": (160, False, "center"),
        }

        for name, (width, stretch, anchor) in columns.items():
            self.tree.column(
                name,
                width=width,
                minwidth=width,
                stretch=stretch,
                anchor=anchor
            )

    # ==========================================================
    # DATA
    # ==========================================================

    def clear_filters(self):
        self.level_filter.set("Tất cả")
        self.search_var.set("")
        self.load_data()

    def get_selected_customer_id(self):
        selected = self.tree.selection()

        if not selected:
            return None

        values = self.tree.item(selected[0], "values")

        if not values:
            return None

        stt = str(values[0])
        return self.customer_id_map.get(stt)

    def load_data(self, keyword=None):
        self.clear_table()
        self.customer_id_map.clear()

        keyword_lower = self.get_keyword(keyword)
        level_selected = self.level_filter.get()

        display_index = 1

        for row in self.db.get_customers():
            if not self.match_filter(row, keyword_lower, level_selected):
                continue

            customer_id = row[0]
            stt = str(display_index)

            self.customer_id_map[stt] = customer_id

            self.tree.insert(
                "",
                tk.END,
                values=(
                    stt,
                    row[1],
                    row[2],
                    row[3],
                    row[4],
                    row[5],
                    row[6]
                )
            )

            display_index += 1

    def clear_table(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

    def get_keyword(self, keyword):
        if keyword is None:
            return self.search_var.get().strip().lower()

        return keyword.strip().lower()

    def match_filter(self, row, keyword, level_selected):
        name = str(row[1]).lower()
        phone = str(row[2]).lower()
        email = str(row[3]).lower()
        address = str(row[4]).lower()
        level = str(row[5])

        if level_selected != "Tất cả" and level != level_selected:
            return False

        row_text = f"{name} {phone} {email} {address} {level.lower()}"

        if keyword and keyword not in row_text:
            return False

        return True

    # ==========================================================
    # ACTIONS
    # ==========================================================

    def add_item(self):
        CustomerForm(
            self.winfo_toplevel(),
            self.db,
            on_success=self.load_data
        )

    def edit_item(self):
        customer_id = self.get_selected_customer_id()

        if not customer_id:
            messagebox.showwarning("Chú ý", "Vui lòng chọn khách hàng cần sửa!")
            return

        CustomerForm(
            self.winfo_toplevel(),
            self.db,
            customer_id=customer_id,
            on_success=self.load_data
        )

    def delete_item(self):
        customer_id = self.get_selected_customer_id()

        if not customer_id:
            messagebox.showwarning("Chú ý", "Vui lòng chọn khách hàng cần xóa!")
            return

        if not messagebox.askyesno("Xác nhận", "Xoá khách hàng này?"):
            return

        try:
            customer = self.db.get_by_id("customers", customer_id)
            customer_name = customer[1] if customer else f"ID {customer_id}"

            self.db.delete("customers", customer_id)
            self.log_action(
                "Xóa khách hàng",
                f"{self.get_current_user_name()} đã xóa khách hàng: {customer_name}"
            )

            self.load_data()

        except Exception as e:
            messagebox.showerror("Lỗi", f"Không thể xóa khách hàng: {e}")

    # ==========================================================
    # HELPERS
    # ==========================================================

    def get_current_user_name(self):
        return getattr(self.winfo_toplevel(), "user_name", "Không rõ")

    def get_current_user_role(self):
        return getattr(self.winfo_toplevel(), "user_role", "Không rõ")

    def log_action(self, action, detail):
        try:
            self.db.add_system_log(
                self.get_current_user_name(),
                self.get_current_user_role(),
                action,
                detail
            )
        except Exception:
            pass