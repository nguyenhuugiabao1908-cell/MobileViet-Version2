import tkinter as tk
from tkinter import messagebox
from ui.base_view import BaseView
from forms.order_form import OrderForm

class OrdersView(BaseView):
    def __init__(self, parent, db, ai=None):
        super().__init__(parent, db, "📦 Quản lý Đơn hàng", "Tạo đơn bán thiết bị, phụ kiện và cập nhật tồn kho", ai)
        
        self.search_var, self.toolbar = self.create_toolbar(self.content, add_cmd=self.add_item, edit_cmd=self.edit_item, delete_cmd=self.delete_item, refresh_cmd=self.load_data)
        
        self.tree = self.create_tree(self.content, ("ID", "Khách hàng", "Thiết bị", "Số lượng", "Tổng tiền", "Thanh toán", "Trạng thái", "Ngày lập"))
        
        self.tree.column("ID", width=50, stretch=False)
        self.tree.column("Khách hàng", width=200, stretch=True)
        self.tree.column("Thiết bị", width=250, stretch=True)
        self.tree.column("Số lượng", width=80, stretch=False, anchor="center")
        self.tree.column("Tổng tiền", width=120, stretch=False)
        self.tree.column("Thanh toán", width=120, stretch=False)
        self.tree.column("Trạng thái", width=120, stretch=False)
        self.tree.column("Ngày lập", width=150, stretch=False)
        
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
        
        for row in self.db.get_orders():
            r = list(row)
            try: r[4] = f"{float(r[4]):,.0f}đ".replace(",", ".")
            except: pass
            
            if search_query:
                row_text = " ".join(str(item).lower() for item in r)
                if search_query not in row_text:
                    continue 
                    
            self.tree.insert("", tk.END, values=r)

    def add_item(self): 
        OrderForm(self.winfo_toplevel(), self.db, on_success=self.load_data)

    def edit_item(self):
        if item_id := self.get_selected_id(self.tree):
            OrderForm(self.winfo_toplevel(), self.db, order_id=item_id, on_success=self.load_data)

    def update_device_stock_status(self, cur, device_id):
        cur.execute("""
            UPDATE devices
            SET status = CASE
                WHEN stock <= 0 THEN 'Hết hàng'
                WHEN stock <= 5 THEN 'Sắp hết'
                ELSE 'Còn hàng'
            END
            WHERE id = ?
        """, (device_id,))

    def delete_item(self):
        item_id = self.get_selected_id(self.tree)

        if not item_id:
            return

        if messagebox.askyesno("Xác nhận", "Bạn có chắc chắn muốn xoá đơn hàng này?"):
            try:
                cur = self.db.conn.cursor()

                # Lấy thông tin đơn trước khi xóa để hoàn lại kho
                order = self.db.get_by_id("orders", item_id)

                if order:
                    device_id = order[2]
                    quantity = int(order[3])
                    status = order[6]

                    # Chỉ hoàn kho nếu đơn chưa hủy
                    if status != "Đã hủy" and device_id:
                        cur.execute(
                            "UPDATE devices SET stock = stock + ? WHERE id=?",
                            (quantity, device_id)
                        )
                        self.update_device_stock_status(cur, device_id)
                        self.db.conn.commit()

                self.db.delete("orders", item_id)
                self.load_data()

            except Exception as e:
                self.db.conn.rollback()
                messagebox.showerror("Lỗi", f"Không thể xoá đơn hàng. Chi tiết: {e}")