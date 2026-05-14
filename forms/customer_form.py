import re
import tkinter as tk
from tkinter import messagebox

from ui.base_form import BaseForm


class CustomerForm(BaseForm):
    LEVELS = ["Thường", "Bạc", "Vàng", "Kim cương"]
    EMAIL_PATTERN = r"^[\w\.-]+@[\w\.-]+\.\w+$"

    def __init__(self, root, db, customer_id=None, on_success=None):
        self.parent_root = root
        self.customer_id = customer_id
        self.old_data = db.get_by_id("customers", customer_id) if customer_id else None

        super().__init__(root, "Khách hàng", db, on_success)

        self.build_fields()
        self.add_save_button(self.save)
        self.bind_enter_later()

    def build_fields(self):
        data = self.old_data

        self.add_field("Họ tên", "name", data[1] if data else "")
        self.add_field("Số điện thoại", "phone", data[2] if data else "")
        self.add_field("Email", "email", data[3] if data else "")
        self.add_field("Địa chỉ", "address", data[4] if data else "")
        self.add_select(
            "Hạng khách hàng",
            "level",
            self.LEVELS,
            data[5] if data else "Thường"
        )

    def bind_enter_later(self):
        try:
            self.parent_root.after(100, self.bind_enter_to_save)
        except Exception:
            self.bind_enter_to_save()

    def get_customer_popup(self):
        try:
            children = list(self.parent_root.winfo_children())

            for widget in reversed(children):
                if isinstance(widget, tk.Toplevel) and widget.winfo_exists():
                    try:
                        if "Khách hàng" in widget.title():
                            return widget
                    except Exception:
                        pass

            for widget in reversed(children):
                if isinstance(widget, tk.Toplevel) and widget.winfo_exists():
                    return widget

        except Exception:
            pass

        try:
            return self.winfo_toplevel()
        except Exception:
            return None

    def bind_enter_to_save(self):
        popup = self.get_customer_popup()

        if not popup:
            return

        def enter_save(event=None):
            self.save()
            return "break"

        try:
            popup.bind("<Return>", enter_save)
            popup.bind("<KP_Enter>", enter_save)
        except Exception:
            pass

        self.bind_children_enter(popup, enter_save)

    def bind_children_enter(self, widget, callback):
        for child in widget.winfo_children():
            try:
                child.bind("<Return>", callback)
                child.bind("<KP_Enter>", callback)
            except Exception:
                pass

            self.bind_children_enter(child, callback)

    def is_duplicate_phone(self, phone):
        cur = self.db.conn.cursor()

        if self.customer_id:
            cur.execute(
                """
                SELECT id
                FROM customers
                WHERE phone=?
                  AND id<>?
                """,
                (phone, self.customer_id)
            )
        else:
            cur.execute(
                """
                SELECT id
                FROM customers
                WHERE phone=?
                """,
                (phone,)
            )

        return cur.fetchone() is not None

    def is_duplicate_email(self, email):
        if not email or email.upper() == "N/A":
            return False

        cur = self.db.conn.cursor()

        if self.customer_id:
            cur.execute(
                """
                SELECT id
                FROM customers
                WHERE LOWER(email)=LOWER(?)
                  AND id<>?
                """,
                (email, self.customer_id)
            )
        else:
            cur.execute(
                """
                SELECT id
                FROM customers
                WHERE LOWER(email)=LOWER(?)
                """,
                (email,)
            )

        return cur.fetchone() is not None

    def validate_name(self, name):
        if not name:
            messagebox.showwarning("Thiếu thông tin", "Vui lòng nhập họ tên khách hàng!")
            return False

        if len(name) < 2:
            messagebox.showwarning("Sai dữ liệu", "Họ tên phải có ít nhất 2 ký tự!")
            return False

        return True

    def validate_phone(self, phone):
        if not phone:
            messagebox.showwarning("Thiếu thông tin", "Vui lòng nhập số điện thoại!")
            return False

        if not phone.isdigit():
            messagebox.showwarning("Sai dữ liệu", "Số điện thoại chỉ được chứa chữ số!")
            return False

        if len(phone) < 9 or len(phone) > 11:
            messagebox.showwarning("Sai dữ liệu", "Số điện thoại phải từ 9 đến 11 chữ số!")
            return False

        if self.is_duplicate_phone(phone):
            messagebox.showwarning(
                "Trùng số điện thoại",
                "Số điện thoại này đã tồn tại trong danh sách khách hàng!"
            )
            return False

        return True

    def normalize_email(self, email):
        email = email.strip()

        if not email:
            return "N/A"

        return email

    def validate_email(self, email):
        if email == "N/A":
            return True

        if not re.match(self.EMAIL_PATTERN, email):
            messagebox.showwarning("Sai dữ liệu", "Email không đúng định dạng!")
            return False

        if self.is_duplicate_email(email):
            messagebox.showwarning(
                "Trùng email",
                "Email này đã tồn tại trong danh sách khách hàng!"
            )
            return False

        return True

    def normalize_address(self, address):
        address = address.strip()

        if not address:
            return "N/A"

        return address

    def normalize_level(self, level):
        level = level.strip()

        if level in self.LEVELS:
            return level

        return "Thường"

    def save(self):
        try:
            values = self.values()

            name = values["name"].strip()
            phone = values["phone"].strip()
            email = self.normalize_email(values["email"])
            address = self.normalize_address(values["address"])
            level = self.normalize_level(values["level"])

            if not self.validate_name(name):
                return

            if not self.validate_phone(phone):
                return

            if not self.validate_email(email):
                return

            payload = (name, phone, email, address, level)

            if self.customer_id:
                self.update_customer(payload)
            else:
                self.add_customer(payload)

            self.success()

        except Exception as e:
            messagebox.showerror("Lỗi", f"Không thể lưu khách hàng: {e}")

    def add_customer(self, payload):
        name, phone, email, address, level = payload

        self.db.add_customer(payload)

        self.log_action(
            "Thêm khách hàng",
            f"Đã thêm khách hàng mới: {name}; SĐT: {phone}; Email: {email}; Hạng: {level}"
        )

    def update_customer(self, payload):
        old = self.old_data

        self.db.update_customer(self.customer_id, payload)

        detail = self.build_update_log_detail(old, payload)
        self.log_action("Sửa khách hàng", detail)

    def build_update_log_detail(self, old, payload):
        name, phone, email, address, level = payload

        if not old:
            return f"Đã sửa thông tin khách hàng: {name}; SĐT: {phone}"

        comparisons = [
            ("Họ tên", old[1], name),
            ("SĐT", old[2], phone),
            ("Email", old[3], email),
            ("Địa chỉ", old[4], address),
            ("Hạng khách hàng", old[5], level),
        ]

        changes = []

        for label, old_value, new_value in comparisons:
            if str(old_value) != str(new_value):
                changes.append(f"{label}: {old_value} → {new_value}")

        if not changes:
            return f"Đã mở form sửa khách hàng {name} nhưng không thay đổi dữ liệu"

        return f"Đã sửa thông tin khách hàng {old[1]}: " + "; ".join(changes)

    def log_action(self, action, detail):
        try:
            user_name = getattr(self.parent_root, "user_name", "Không rõ")
            user_role = getattr(self.parent_root, "user_role", "Không rõ")

            self.db.add_system_log(
                user_name,
                user_role,
                action,
                detail
            )
        except Exception:
            pass