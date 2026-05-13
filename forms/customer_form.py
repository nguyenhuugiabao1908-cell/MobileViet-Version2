import re
from tkinter import messagebox
from ui.base_form import BaseForm


class CustomerForm(BaseForm):
    def __init__(self, root, db, customer_id=None, on_success=None):
        super().__init__(root, "Khách hàng", db, on_success)
        self.customer_id = customer_id
        data = db.get_by_id("customers", customer_id) if customer_id else None

        self.add_field("Họ tên", "name", data[1] if data else "")
        self.add_field("Số điện thoại", "phone", data[2] if data else "")
        self.add_field("Email", "email", data[3] if data else "")
        self.add_field("Địa chỉ", "address", data[4] if data else "")
        self.add_select(
            "Hạng khách hàng",
            "level",
            ["Thường", "Bạc", "Vàng", "Kim cương"],
            data[5] if data else "Thường"
        )
        self.add_save_button(self.save)

    def save(self):
        try:
            v = self.values()

            name = v["name"].strip()
            phone = v["phone"].strip()
            email = v["email"].strip()
            address = v["address"].strip()
            level = v["level"].strip()

            # ===== VALIDATE HỌ TÊN =====
            if not name:
                messagebox.showwarning("Thiếu thông tin", "Vui lòng nhập họ tên khách hàng!")
                return

            if len(name) < 2:
                messagebox.showwarning("Sai dữ liệu", "Họ tên phải có ít nhất 2 ký tự!")
                return

            # ===== VALIDATE SỐ ĐIỆN THOẠI =====
            if not phone:
                messagebox.showwarning("Thiếu thông tin", "Vui lòng nhập số điện thoại!")
                return

            if not phone.isdigit():
                messagebox.showwarning("Sai dữ liệu", "Số điện thoại chỉ được chứa chữ số!")
                return

            if len(phone) < 9 or len(phone) > 11:
                messagebox.showwarning("Sai dữ liệu", "Số điện thoại phải từ 9 đến 11 chữ số!")
                return

            # ===== VALIDATE EMAIL =====
            if email:
                email_pattern = r"^[\w\.-]+@[\w\.-]+\.\w+$"
                if not re.match(email_pattern, email):
                    messagebox.showwarning("Sai dữ liệu", "Email không đúng định dạng!")
                    return
            else:
                email = "N/A"

            # ===== XỬ LÝ ĐỊA CHỈ / HẠNG =====
            if not address:
                address = "N/A"

            if not level:
                level = "Thường"

            payload = (name, phone, email, address, level)

            if self.customer_id:
                self.db.update_customer(self.customer_id, payload)
            else:
                self.db.add_customer(payload)

            self.success()

        except Exception as e:
            messagebox.showerror("Lỗi", f"Không thể lưu khách hàng: {e}")