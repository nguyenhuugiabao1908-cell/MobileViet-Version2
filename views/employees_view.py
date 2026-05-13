import tkinter as tk
from tkinter import messagebox
from ui.base_view import BaseView
from forms.employee_form import EmployeeForm

class EmployeesView(BaseView):
    def __init__(self, parent, db, ai=None):
        super().__init__(parent, db, "👨‍💼 Quản lý nhân viên", "Theo dõi nhân viên bán hàng, kỹ thuật và quản lý", ai)
        self.create_toolbar(self.content, add_cmd=self.add_item, edit_cmd=self.edit_item, delete_cmd=self.delete_item, refresh_cmd=self.load_data)
        self.tree = self.create_tree(self.content, ("ID", "Họ tên", "Chức vụ", "SĐT", "Email", "Lương", "Trạng thái"))
        
        # --- CẤU HÌNH TĂNG MẠNH WIDTH ĐỂ ÉP FULL MÀN HÌNH ---
        self.tree.column("ID", width=60, stretch=tk.NO)
        self.tree.column("Họ tên", width=350, stretch=tk.YES)  # Tăng lên 350
        self.tree.column("Chức vụ", width=150, stretch=tk.NO)
        self.tree.column("SĐT", width=180, stretch=tk.NO)      # Tăng lên 180
        self.tree.column("Email", width=350, stretch=tk.YES)   # Tăng lên 350
        self.tree.column("Lương", width=180, stretch=tk.NO)    # Tăng lên 180
        self.tree.column("Trạng thái", width=150, stretch=tk.NO)

        self.load_data()

    def load_data(self):
        for i in self.tree.get_children(): self.tree.delete(i)
        for row in self.db.get_employees():
            r = list(row)
            r[5] = f"{r[5]:,.0f}".replace(",", ".") + "đ"  # Format Lương
            self.tree.insert("", tk.END, values=r)

    def add_item(self): EmployeeForm(self.winfo_toplevel(), self.db, on_success=self.load_data)
    
    def edit_item(self):
        if item_id := self.get_selected_id(self.tree): EmployeeForm(self.winfo_toplevel(), self.db, employee_id=item_id, on_success=self.load_data)

    def delete_item(self):
        if (item_id := self.get_selected_id(self.tree)) and messagebox.askyesno("Xác nhận", "Xoá nhân viên này?"):
            self.db.delete("employees", item_id)
            self.load_data()