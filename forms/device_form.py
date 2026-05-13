import tkinter as tk
from tkinter import ttk, messagebox
from ui.base_form import BaseForm

class DeviceForm(BaseForm):
    def __init__(self, root, db, device_id=None, on_success=None):
        super().__init__(root, "Thiết bị", db, on_success)
        self.device_id = device_id
        self.root = root 
        
        data = db.get_by_id("devices", device_id) if device_id else None

        self.add_field("Tên thiết bị", "name", data[1] if data else "")
        self.add_field("Hãng", "brand", data[2] if data else "")
        self.add_select("Loại", "category", ["Điện thoại", "Máy tính bảng", "Laptop", "Phụ kiện", "Đồng hồ"], data[3] if data else "")
        self.add_field("RAM", "ram", data[4] if data else "")
        self.add_field("Bộ nhớ", "storage", data[5] if data else "")
        self.add_field("Giá nhập", "cost_price", str(data[6]) if data else "")
        self.add_field("Giá bán", "sale_price", str(data[7]) if data else "")
        self.add_field("Tồn kho", "stock", str(data[8]) if data else "")
        
        # --- ĐÃ XOÁ BỎ Ô NHẬP "TRẠNG THÁI" THỦ CÔNG ---
        
        self.add_save_button(self.save)
        
        self.root.after(50, self.squeeze_form)

    def squeeze_form(self):
        toplevels = [w for w in self.root.winfo_children() if isinstance(w, tk.Toplevel)]
        if not toplevels: return
        top = toplevels[-1]
        
        def compress(widget):
            for child in widget.winfo_children():
                if isinstance(child, (tk.Label, tk.Entry, ttk.Combobox, tk.Button)):
                    try:
                        child.pack_configure(pady=(0, 2), ipady=3)
                    except:
                        pass
                compress(child)
                
        compress(top)
        
        # Form đã bớt đi 1 ô nên ta ép chiều cao xuống 580px cho càng gọn đẹp
        top.geometry("450x580")

    def save(self):
        try:
            v = self.values()

            name = v["name"].strip()
            brand = v["brand"].strip()
            category = v["category"].strip()
            ram = v["ram"].strip()
            storage = v["storage"].strip()
            cost_price_text = v["cost_price"].strip()
            sale_price_text = v["sale_price"].strip()
            stock_text = v["stock"].strip()

            # ===== VALIDATE DỮ LIỆU BẮT BUỘC =====
            if not name:
                messagebox.showwarning("Thiếu thông tin", "Vui lòng nhập tên thiết bị!")
                return

            if not brand:
                messagebox.showwarning("Thiếu thông tin", "Vui lòng nhập hãng thiết bị!")
                return

            if not category:
                messagebox.showwarning("Thiếu thông tin", "Vui lòng chọn loại thiết bị!")
                return

            if not cost_price_text:
                messagebox.showwarning("Thiếu thông tin", "Vui lòng nhập giá nhập!")
                return

            if not sale_price_text:
                messagebox.showwarning("Thiếu thông tin", "Vui lòng nhập giá bán!")
                return

            if not stock_text:
                messagebox.showwarning("Thiếu thông tin", "Vui lòng nhập tồn kho!")
                return

            # ===== ÉP KIỂU SỐ =====
            try:
                cost_price = float(cost_price_text)
            except ValueError:
                messagebox.showwarning("Sai dữ liệu", "Giá nhập phải là số!")
                return

            try:
                sale_price = float(sale_price_text)
            except ValueError:
                messagebox.showwarning("Sai dữ liệu", "Giá bán phải là số!")
                return

            try:
                stock_qty = int(stock_text)
            except ValueError:
                messagebox.showwarning("Sai dữ liệu", "Tồn kho phải là số nguyên!")
                return

            # ===== KIỂM TRA GIÁ TRỊ HỢP LỆ =====
            if cost_price < 0:
                messagebox.showwarning("Sai dữ liệu", "Giá nhập không được âm!")
                return

            if sale_price < 0:
                messagebox.showwarning("Sai dữ liệu", "Giá bán không được âm!")
                return

            if sale_price < cost_price:
                messagebox.showwarning(
                    "Sai dữ liệu",
                    "Giá bán không được nhỏ hơn giá nhập!"
                )
                return

            if stock_qty < 0:
                messagebox.showwarning("Sai dữ liệu", "Tồn kho không được âm!")
                return

            # ===== TỰ ĐỘNG TÍNH TRẠNG THÁI TỪ TỒN KHO =====
            if stock_qty == 0:
                auto_status = "Hết hàng"
            elif stock_qty <= 5:
                auto_status = "Sắp hết"
            else:
                auto_status = "Còn hàng"

            existing = self.db.get_by_id("devices", self.device_id) if self.device_id else None
            img_path = existing[10] if existing and len(existing) > 10 else ""

            payload = (
                name,
                brand,
                category,
                ram if ram else "N/A",
                storage if storage else "N/A",
                cost_price,
                sale_price,
                stock_qty,
                auto_status,
                img_path
            )

            if self.device_id:
                self.db.update_device(self.device_id, payload)
            else:
                self.db.add_device(payload)

            self.success()

        except Exception as e:
            messagebox.showerror("Lỗi", f"Không thể lưu thiết bị: {e}")