import re
from tkinter import messagebox

from ui.base_form import BaseForm


class EmployeeForm(BaseForm):
    ROLES = ["Quản lý", "Bán hàng", "Kỹ thuật", "Kế toán", "Kho"]
    STATUSES = ["Đang làm", "Nghỉ phép", "Đã nghỉ"]
    EMAIL_PATTERN = r"^[\w\.-]+@[\w\.-]+\.\w+$"

    def __init__(self, root, db, employee_id=None, on_success=None):
        super().__init__(root, "Nhân viên", db, on_success)

        self.root = root
        self.employee_id = employee_id
        self.old_data = db.get_by_id("employees", employee_id) if employee_id else None

        self.build_fields()
        self.add_save_button(self.save)

    # ==========================================================
    # UI
    # ==========================================================

    def build_fields(self):
        data = self.old_data

        self.add_field("Họ tên", "name", data[1] if data else "")
        self.add_select(
            "Chức vụ",
            "role",
            self.ROLES,
            data[2] if data else "Bán hàng"
        )
        self.add_field("SĐT", "phone", data[3] if data else "")
        self.add_field("Email", "email", data[4] if data else "")
        self.add_field("Lương", "salary", str(data[5]) if data else "")
        self.add_select(
            "Trạng thái",
            "status",
            self.STATUSES,
            data[6] if data else "Đang làm"
        )

    # ==========================================================
    # VALIDATION
    # ==========================================================

    def is_duplicate_phone(self, phone):
        cur = self.db.conn.cursor()

        if self.employee_id:
            cur.execute(
                """
                SELECT id
                FROM employees
                WHERE phone=?
                  AND id<>?
                """,
                (phone, self.employee_id)
            )
        else:
            cur.execute(
                """
                SELECT id
                FROM employees
                WHERE phone=?
                """,
                (phone,)
            )

        return cur.fetchone() is not None

    def is_duplicate_email(self, email):
        cur = self.db.conn.cursor()

        if self.employee_id:
            cur.execute(
                """
                SELECT id
                FROM employees
                WHERE LOWER(email)=LOWER(?)
                  AND id<>?
                """,
                (email, self.employee_id)
            )
        else:
            cur.execute(
                """
                SELECT id
                FROM employees
                WHERE LOWER(email)=LOWER(?)
                """,
                (email,)
            )

        return cur.fetchone() is not None

    def validate_name(self, name):
        if not name:
            messagebox.showwarning("Thiếu thông tin", "Vui lòng nhập họ tên nhân viên!")
            return False

        if len(name) < 2:
            messagebox.showwarning("Sai dữ liệu", "Họ tên phải có ít nhất 2 ký tự!")
            return False

        return True

    def validate_role(self, role):
        if role not in self.ROLES:
            messagebox.showwarning("Sai dữ liệu", "Chức vụ không hợp lệ!")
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
                "Số điện thoại này đã tồn tại trong danh sách nhân viên!"
            )
            return False

        return True

    def validate_email(self, email):
        if not email:
            messagebox.showwarning("Thiếu thông tin", "Vui lòng nhập email nhân viên!")
            return False

        if not re.match(self.EMAIL_PATTERN, email):
            messagebox.showwarning("Sai dữ liệu", "Email không đúng định dạng!")
            return False

        if self.is_duplicate_email(email):
            messagebox.showwarning(
                "Trùng email",
                "Email này đã tồn tại trong danh sách nhân viên!"
            )
            return False

        return True

    def parse_salary(self, salary_text):
        if not salary_text:
            messagebox.showwarning("Thiếu thông tin", "Vui lòng nhập lương!")
            return None

        try:
            salary = float(str(salary_text).replace(",", "").replace(".", "").strip())
        except ValueError:
            messagebox.showwarning("Sai dữ liệu", "Lương phải là số!")
            return None

        if salary < 0:
            messagebox.showwarning("Sai dữ liệu", "Lương không được âm!")
            return None

        return salary

    def normalize_status(self, status):
        if status in self.STATUSES:
            return status

        return "Đang làm"

    # ==========================================================
    # SAVE
    # ==========================================================

    def save(self):
        try:
            values = self.values()

            name = values["name"].strip()
            role = values["role"].strip()
            phone = values["phone"].strip()
            email = values["email"].strip()
            salary_text = values["salary"].strip()
            status = self.normalize_status(values["status"].strip())

            if not self.validate_name(name):
                return

            if not self.validate_role(role):
                return

            if not self.validate_phone(phone):
                return

            if not self.validate_email(email):
                return

            salary = self.parse_salary(salary_text)

            if salary is None:
                return

            payload = (name, role, phone, email, salary, status)

            if self.employee_id:
                self.update_employee(payload)
            else:
                self.add_employee(payload)

            self.success()

        except Exception as e:
            messagebox.showerror("Lỗi", f"Không thể lưu nhân viên: {e}")

    def add_employee(self, payload):
        name, role, phone, email, salary, status = payload

        self.db.add_employee(payload)

        self.log_action(
            "Thêm nhân viên",
            f"Đã thêm nhân viên mới: {name}; Chức vụ: {role}; SĐT: {phone}; Email: {email}; Lương: {self.format_money(salary)}; Trạng thái: {status}"
        )

    def update_employee(self, payload):
        old = self.old_data

        self.db.update_employee(self.employee_id, payload)

        detail = self.build_update_log_detail(old, payload)
        self.log_action("Sửa nhân viên", detail)

    def build_update_log_detail(self, old, payload):
        name, role, phone, email, salary, status = payload

        if not old:
            return f"Đã sửa nhân viên: {name}"

        comparisons = [
            ("Họ tên", old[1], name),
            ("Chức vụ", old[2], role),
            ("SĐT", old[3], phone),
            ("Email", old[4], email),
            ("Lương", float(old[5]), salary),
            ("Trạng thái", old[6], status),
        ]

        changes = []

        for label, old_value, new_value in comparisons:
            if old_value == new_value:
                continue

            if label == "Lương":
                changes.append(
                    f"{label}: {self.format_money(old_value)} → {self.format_money(new_value)}"
                )
            else:
                changes.append(f"{label}: {old_value} → {new_value}")

        if not changes:
            return f"Đã mở form sửa nhân viên {name} nhưng không thay đổi dữ liệu"

        return f"Đã sửa nhân viên {old[1]}: " + "; ".join(changes)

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