import tkinter as tk
from tkinter import ttk, messagebox

from ui.base_form import BaseForm


class DeviceForm(BaseForm):
    CATEGORIES = ["Điện thoại", "Máy tính bảng", "Laptop", "Phụ kiện", "Đồng hồ"]

    def __init__(self, root, db, device_id=None, on_success=None):
        super().__init__(root, "Thiết bị", db, on_success)

        self.root = root
        self.device_id = device_id
        self.old_data = db.get_by_id("devices", device_id) if device_id else None

        self.build_fields()
        self.add_save_button(self.save)

        self.root.after(50, self.squeeze_form)

    # ==========================================================
    # UI
    # ==========================================================

    def build_fields(self):
        data = self.old_data

        self.add_field("Tên thiết bị", "name", data[1] if data else "")
        self.add_field("Hãng", "brand", data[2] if data else "")
        self.add_select(
            "Loại",
            "category",
            self.CATEGORIES,
            data[3] if data else ""
        )
        self.add_field("RAM", "ram", data[4] if data else "")
        self.add_field("Bộ nhớ", "storage", data[5] if data else "")
        self.add_field("Giá nhập", "cost_price", str(data[6]) if data else "")
        self.add_field("Giá bán", "sale_price", str(data[7]) if data else "")
        self.add_field("Tồn kho", "stock", str(data[8]) if data else "")

    def squeeze_form(self):
        toplevels = [
            widget for widget in self.root.winfo_children()
            if isinstance(widget, tk.Toplevel)
        ]

        if not toplevels:
            return

        top = toplevels[-1]

        def compress(widget):
            for child in widget.winfo_children():
                if isinstance(child, (tk.Label, tk.Entry, ttk.Combobox, tk.Button)):
                    try:
                        child.pack_configure(pady=(0, 2), ipady=3)
                    except Exception:
                        pass

                compress(child)

        compress(top)
        top.geometry("450x580")

    # ==========================================================
    # VALIDATION
    # ==========================================================

    def is_duplicate_device_name(self, name):
        cur = self.db.conn.cursor()

        if self.device_id:
            cur.execute(
                """
                SELECT id
                FROM devices
                WHERE LOWER(name)=LOWER(?)
                  AND id<>?
                """,
                (name, self.device_id)
            )
        else:
            cur.execute(
                """
                SELECT id
                FROM devices
                WHERE LOWER(name)=LOWER(?)
                """,
                (name,)
            )

        return cur.fetchone() is not None

    def parse_float(self, value, field_name):
        try:
            number = float(str(value).replace(",", "").replace(".", "").strip())
        except ValueError:
            messagebox.showwarning("Sai dữ liệu", f"{field_name} phải là số!")
            return None

        if number < 0:
            messagebox.showwarning("Sai dữ liệu", f"{field_name} không được âm!")
            return None

        return number

    def parse_int(self, value, field_name):
        try:
            number = int(str(value).strip())
        except ValueError:
            messagebox.showwarning("Sai dữ liệu", f"{field_name} phải là số nguyên!")
            return None

        if number < 0:
            messagebox.showwarning("Sai dữ liệu", f"{field_name} không được âm!")
            return None

        return number

    def validate_required(self, name, brand, category, cost_text, sale_text, stock_text):
        required_fields = [
            (name, "Vui lòng nhập tên thiết bị!"),
            (brand, "Vui lòng nhập hãng thiết bị!"),
            (category, "Vui lòng chọn loại thiết bị!"),
            (cost_text, "Vui lòng nhập giá nhập!"),
            (sale_text, "Vui lòng nhập giá bán!"),
            (stock_text, "Vui lòng nhập tồn kho!"),
        ]

        for value, message in required_fields:
            if not value:
                messagebox.showwarning("Thiếu thông tin", message)
                return False

        if self.is_duplicate_device_name(name):
            messagebox.showwarning(
                "Trùng thiết bị",
                "Tên thiết bị này đã tồn tại trong danh sách!"
            )
            return False

        return True

    def get_auto_status(self, stock_qty):
        if stock_qty == 0:
            return "Hết hàng"

        if stock_qty <= 5:
            return "Sắp hết"

        return "Còn hàng"

    # ==========================================================
    # SAVE
    # ==========================================================

    def save(self):
        try:
            values = self.values()

            name = values["name"].strip()
            brand = values["brand"].strip()
            category = values["category"].strip()
            ram = values["ram"].strip() or "N/A"
            storage = values["storage"].strip() or "N/A"
            cost_text = values["cost_price"].strip()
            sale_text = values["sale_price"].strip()
            stock_text = values["stock"].strip()

            if not self.validate_required(
                name,
                brand,
                category,
                cost_text,
                sale_text,
                stock_text
            ):
                return

            cost_price = self.parse_float(cost_text, "Giá nhập")
            if cost_price is None:
                return

            sale_price = self.parse_float(sale_text, "Giá bán")
            if sale_price is None:
                return

            if sale_price < cost_price:
                messagebox.showwarning(
                    "Sai dữ liệu",
                    "Giá bán không được nhỏ hơn giá nhập!"
                )
                return

            stock_qty = self.parse_int(stock_text, "Tồn kho")
            if stock_qty is None:
                return

            auto_status = self.get_auto_status(stock_qty)
            image_path = self.get_existing_image_path()

            payload = (
                name,
                brand,
                category,
                ram,
                storage,
                cost_price,
                sale_price,
                stock_qty,
                auto_status,
                image_path
            )

            if self.device_id:
                self.update_device(payload)
            else:
                self.add_device(payload, name, brand, category, stock_qty, sale_price)

            self.success()

        except Exception as e:
            messagebox.showerror("Lỗi", f"Không thể lưu thiết bị: {e}")

    def get_existing_image_path(self):
        if self.old_data and len(self.old_data) > 10:
            return self.old_data[10]

        return ""

    def add_device(self, payload, name, brand, category, stock_qty, sale_price):
        self.db.add_device(payload)

        self.log_action(
            "Thêm thiết bị",
            f"Đã thêm thiết bị mới: {name} - "
            f"Hãng: {brand} - "
            f"Loại: {category} - "
            f"Tồn kho: {stock_qty} - "
            f"Giá bán: {self.format_money(sale_price)}"
        )

    def update_device(self, payload):
        old = self.old_data
        self.db.update_device(self.device_id, payload)

        detail = self.build_update_log_detail(old, payload)
        self.log_action("Sửa thiết bị", detail)

    def build_update_log_detail(self, old, new_payload):
        if not old:
            return "Đã sửa thiết bị nhưng không tìm thấy dữ liệu cũ để so sánh."

        (
            name,
            brand,
            category,
            ram,
            storage,
            cost_price,
            sale_price,
            stock_qty,
            status,
            _
        ) = new_payload

        old_name = old[1]
        comparisons = [
            ("Tên thiết bị", old[1], name),
            ("Hãng", old[2], brand),
            ("Loại", old[3], category),
            ("RAM", old[4], ram),
            ("Bộ nhớ", old[5], storage),
            ("Giá nhập", float(old[6]), cost_price),
            ("Giá bán", float(old[7]), sale_price),
            ("Tồn kho", int(old[8]), stock_qty),
            ("Trạng thái", old[9], status),
        ]

        changes = []

        for label, old_value, new_value in comparisons:
            if old_value == new_value:
                continue

            if label in ["Giá nhập", "Giá bán"]:
                changes.append(
                    f"{label}: {self.format_money(old_value)} → {self.format_money(new_value)}"
                )
            else:
                changes.append(f"{label}: {old_value} → {new_value}")

        if not changes:
            return f"Đã mở form sửa thiết bị {name} nhưng không thay đổi dữ liệu"

        return f"Đã sửa thiết bị {old_name}: " + "; ".join(changes)

    # ==========================================================
    # HELPERS
    # ==========================================================

    def log_action(self, action, detail):
        try:
            user_name = getattr(self.root, "user_name", "Không rõ")
            user_role = getattr(self.root, "user_role", "Không rõ")

            self.db.add_system_log(
                user_name,
                user_role,
                action,
                detail
            )
        except Exception:
            pass

    def format_money(self, value):
        try:
            return f"{float(value):,.0f}đ".replace(",", ".")
        except Exception:
            return str(value)