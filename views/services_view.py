import tkinter as tk
from tkinter import messagebox

from ui.base_view import BaseView
from forms.service_form import ServiceForm


class ServicesView(BaseView):
    def __init__(self, parent, db, ai=None):
        super().__init__(
            parent,
            db,
            "🔧 Bảo hành / Sửa chữa",
            "Tiếp nhận máy lỗi, theo dõi sửa chữa và bảo hành",
            ai
        )

        self.service_id_map = {}

        self.search_var, self.toolbar = self.create_toolbar(
            self.content,
            add_cmd=self.add_item,
            edit_cmd=self.edit_item,
            delete_cmd=self.delete_item,
            refresh_cmd=self.load_data
        )

        self.build_table()
        self.search_var.trace_add("write", lambda *_: self.load_data())
        self.load_data()

    # ==========================================================
    # UI
    # ==========================================================

    def build_table(self):
        self.tree = self.create_tree(
            self.content,
            (
                "STT",
                "Khách hàng",
                "Loại dịch vụ",
                "Thiết bị",
                "Lỗi",
                "Phí",
                "Trạng thái",
                "Ngày nhận"
            )
        )

        columns = {
            "STT": (50, False, "center"),
            "Khách hàng": (180, False, "w"),
            "Loại dịch vụ": (110, False, "center"),
            "Thiết bị": (200, True, "w"),
            "Lỗi": (220, True, "w"),
            "Phí": (100, False, "center"),
            "Trạng thái": (130, False, "center"),
            "Ngày nhận": (150, False, "center"),
        }

        for name, (width, stretch, anchor) in columns.items():
            self.tree.column(
                name,
                width=width,
                stretch=stretch,
                anchor=anchor
            )

    # ==========================================================
    # DATA
    # ==========================================================

    def clear_table(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

    def get_selected_service_id(self):
        selected = self.tree.selection()

        if not selected:
            return None

        values = self.tree.item(selected[0], "values")

        if not values:
            return None

        stt = str(values[0])
        return self.service_id_map.get(stt)

    def load_data(self, search_query=None):
        self.clear_table()
        self.service_id_map.clear()

        if search_query is None:
            keyword = self.search_var.get().strip().lower()
        else:
            keyword = search_query.strip().lower()

        display_index = 1

        for row in self.db.get_services():
            real_id = row[0]
            display_row = list(row)
            display_row[5] = self.format_money(display_row[5])

            if keyword:
                row_text = " ".join(str(item).lower() for item in display_row)

                if keyword not in row_text:
                    continue

            stt = str(display_index)
            self.service_id_map[stt] = real_id
            display_row[0] = stt

            self.tree.insert("", tk.END, values=display_row)
            display_index += 1

    # ==========================================================
    # ACTIONS
    # ==========================================================

    def add_item(self):
        ServiceForm(
            self.winfo_toplevel(),
            self.db,
            on_success=self.load_data
        )

    def edit_item(self):
        service_id = self.get_selected_service_id()

        if not service_id:
            messagebox.showwarning("Chú ý", "Vui lòng chọn phiếu dịch vụ cần sửa!")
            return

        ServiceForm(
            self.winfo_toplevel(),
            self.db,
            service_id=service_id,
            on_success=self.load_data
        )

    def delete_item(self):
        service_id = self.get_selected_service_id()

        if not service_id:
            messagebox.showwarning("Chú ý", "Vui lòng chọn phiếu dịch vụ cần xóa!")
            return

        if not messagebox.askyesno("Xác nhận", "Xoá phiếu dịch vụ này?"):
            return

        try:
            self.db.delete("services", service_id)
            self.load_data()

        except Exception as e:
            messagebox.showerror("Lỗi", f"Không thể xóa phiếu dịch vụ: {e}")

    # ==========================================================
    # HELPERS
    # ==========================================================

    def format_money(self, value):
        try:
            return f"{float(value):,.0f}đ".replace(",", ".")
        except Exception:
            return str(value)