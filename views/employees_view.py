import tkinter as tk
from tkinter import messagebox

from ui.base_view import BaseView
from forms.employee_form import EmployeeForm


class EmployeesView(BaseView):
    def __init__(self, parent, db, ai=None):
        super().__init__(
            parent,
            db,
            "👨‍💼 Quản lý nhân viên",
            "Theo dõi nhân viên bán hàng, kỹ thuật và quản lý",
            ai
        )

        self.employee_id_map = {}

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

    def build_table(self):
        self.tree = self.create_tree(
            self.content,
            (
                "STT",
                "Họ tên",
                "Chức vụ",
                "SĐT",
                "Email",
                "Lương",
                "Trạng thái"
            )
        )

        columns = {
            "STT": (60, tk.NO, "center"),
            "Họ tên": (350, tk.YES, "w"),
            "Chức vụ": (150, tk.NO, "center"),
            "SĐT": (180, tk.NO, "center"),
            "Email": (350, tk.YES, "w"),
            "Lương": (180, tk.NO, "center"),
            "Trạng thái": (150, tk.NO, "center"),
        }

        for name, (width, stretch, anchor) in columns.items():
            self.tree.column(
                name,
                width=width,
                stretch=stretch,
                anchor=anchor
            )

    def clear_table(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

    def get_search_keyword(self):
        if not hasattr(self, "search_var"):
            return ""

        return self.search_var.get().strip().lower()

    def get_selected_employee_id(self):
        selected = self.tree.selection()

        if not selected:
            return None

        values = self.tree.item(selected[0], "values")

        if not values:
            return None

        stt = str(values[0])
        return self.employee_id_map.get(stt)

    def match_keyword(self, row, keyword):
        if not keyword:
            return True

        row_text = " ".join(str(item).lower() for item in row)
        return keyword in row_text

    def load_data(self):
        self.clear_table()
        self.employee_id_map.clear()

        keyword = self.get_search_keyword()
        display_index = 1

        for row in self.db.get_employees():
            if not self.match_keyword(row, keyword):
                continue

            real_id = row[0]
            stt = str(display_index)

            self.employee_id_map[stt] = real_id

            display_row = list(row)
            display_row[0] = stt
            display_row[5] = self.format_salary(display_row[5])

            self.tree.insert("", tk.END, values=display_row)
            display_index += 1

    def add_item(self):
        EmployeeForm(
            self.winfo_toplevel(),
            self.db,
            on_success=self.load_data
        )

    def edit_item(self):
        employee_id = self.get_selected_employee_id()

        if not employee_id:
            messagebox.showwarning("Chú ý", "Vui lòng chọn nhân viên cần sửa!")
            return

        EmployeeForm(
            self.winfo_toplevel(),
            self.db,
            employee_id=employee_id,
            on_success=self.load_data
        )

    def delete_item(self):
        employee_id = self.get_selected_employee_id()

        if not employee_id:
            messagebox.showwarning("Chú ý", "Vui lòng chọn nhân viên cần xóa!")
            return

        if not messagebox.askyesno("Xác nhận", "Xoá nhân viên này?"):
            return

        try:
            self.db.delete("employees", employee_id)
            self.load_data()

        except Exception as e:
            messagebox.showerror("Lỗi", f"Không thể xóa nhân viên: {e}")

    def format_salary(self, value):
        try:
            return f"{float(value):,.0f}đ".replace(",", ".")
        except Exception:
            return str(value)