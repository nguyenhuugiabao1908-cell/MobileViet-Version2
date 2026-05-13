import tkinter as tk
from tkinter import messagebox
from ui.base_view import BaseView
from forms.service_form import ServiceForm

class ServicesView(BaseView):
    def __init__(self, parent, db, ai=None):
        super().__init__(parent, db, "🔧 Bảo hành / Sửa chữa", "Tiếp nhận máy lỗi, theo dõi sửa chữa và bảo hành", ai)
        
        self.create_toolbar(self.content, add_cmd=self.add_item, edit_cmd=self.edit_item, delete_cmd=self.delete_item, refresh_cmd=self.load_data)
        
        self.tree = self.create_tree(self.content, ("ID", "Khách hàng", "Loại dịch vụ", "Thiết bị", "Lỗi", "Phí", "Trạng thái", "Ngày nhận"))
        
        self.tree.column("ID", width=50, stretch=False)
        self.tree.column("Khách hàng", width=180, stretch=False)
        self.tree.column("Loại dịch vụ", width=100, stretch=False)
        self.tree.column("Thiết bị", width=200, stretch=True) 
        self.tree.column("Lỗi", width=200, stretch=True)      
        self.tree.column("Phí", width=100, stretch=False)
        self.tree.column("Trạng thái", width=120, stretch=False)
        self.tree.column("Ngày nhận", width=150, stretch=False) 

        self.load_data()
        self._setup_realtime_search()

    def _setup_realtime_search(self):
        def bind_entry(widget):
            for child in widget.winfo_children():
                if isinstance(child, tk.Entry):
                    child.bind('<KeyRelease>', lambda e: self.load_data(e.widget.get()))
                else: 
                    bind_entry(child)
        bind_entry(self.content)

    def load_data(self, search_query=""):
        for i in self.tree.get_children(): self.tree.delete(i)
        search_query = search_query.strip().lower()
        
        for row in self.db.get_services():
            r = list(row)
            r[5] = f"{r[5]:,.0f}".replace(",", ".") + "đ"  
            
            if search_query:
                row_text = " ".join(str(item).lower() for item in r)
                if search_query not in row_text:
                    continue 
                    
            self.tree.insert("", tk.END, values=r)

    def add_item(self): 
        ServiceForm(self.winfo_toplevel(), self.db, on_success=self.load_data)

    def edit_item(self):
        if item_id := self.get_selected_id(self.tree):
            ServiceForm(self.winfo_toplevel(), self.db, service_id=item_id, on_success=self.load_data)

    def delete_item(self):
        if (item_id := self.get_selected_id(self.tree)) and messagebox.askyesno("Xác nhận", "Xoá phiếu dịch vụ này?"):
            self.db.delete("services", item_id)
            self.load_data()