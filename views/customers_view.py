import tkinter as tk
from tkinter import messagebox
from ui.base_view import BaseView
from forms.customer_form import CustomerForm

class CustomersView(BaseView):
    def __init__(self, parent, db, ai=None):
        super().__init__(parent, db, "👥 Quản lý khách hàng", "Lưu thông tin khách mua thiết bị, bảo hành và công nợ", ai)

        self.search_var, _ = self.create_toolbar(
            self.content, 
            add_cmd=self.add_item, 
            edit_cmd=self.edit_item, 
            delete_cmd=self.delete_item, 
            refresh_cmd=self.load_data
        )

        # --- ĐÃ SỬA: KHAI BÁO ĐẦY ĐỦ 7 CỘT ĐỂ KHỚP VỚI DATABASE ---
        self.tree = self.create_tree(self.content, (
            "ID", "Họ tên", "SĐT", "Email", "Địa chỉ", "Hạng khách hàng", "Ngày tạo"
        ))

        # --- CĂN CHỈNH KÍCH THƯỚC CỘT: Cho SĐT, Hạng và Ngày tạo ra giữa cho đẹp ---
        self.tree.column("ID", width=60, minwidth=60, stretch=False, anchor="center")
        self.tree.column("Họ tên", width=200, minwidth=200, stretch=True)
        self.tree.column("SĐT", width=120, minwidth=120, stretch=False, anchor="center")
        self.tree.column("Email", width=200, minwidth=200, stretch=True)
        self.tree.column("Địa chỉ", width=250, minwidth=250, stretch=True)
        self.tree.column("Hạng khách hàng", width=130, minwidth=130, stretch=False, anchor="center")
        self.tree.column("Ngày tạo", width=160, minwidth=160, stretch=False, anchor="center")

        self.search_var.trace_add("write", lambda *_: self.load_data(self.search_var.get()))
        self.load_data()

    def load_data(self, keyword=""):
        for i in self.tree.get_children(): 
            self.tree.delete(i)
            
        keyword_lower = keyword.lower()
        for row in self.db.get_customers():
            # Lọc tìm kiếm theo Tên hoặc Số điện thoại
            if keyword_lower in str(row[1]).lower() or keyword_lower in str(row[2]):
                self.tree.insert("", tk.END, values=row)

    def add_item(self): 
        CustomerForm(self.winfo_toplevel(), self.db, on_success=self.load_data)
    
    def edit_item(self):
        if item_id := self.get_selected_id(self.tree): 
            CustomerForm(self.winfo_toplevel(), self.db, customer_id=item_id, on_success=self.load_data)

    def delete_item(self):
        if (item_id := self.get_selected_id(self.tree)) and messagebox.askyesno("Xác nhận", "Xoá khách hàng này?"):
            self.db.delete("customers", item_id)
            self.load_data()