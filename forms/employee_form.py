import re
from tkinter import messagebox
from ui.base_form import BaseForm


class EmployeeForm(BaseForm):
    def __init__(self, root, db, employee_id=None, on_success=None):
        super().__init__(root, "Nhân viên", db, on_success)
        self.employee_id = employee_id
        data = db.get_by_id("employees", employee_id) if employee_id else None

        self.add_field("Họ tên", "name", data[1] if data else "")
        self.add_select(
            "Chức vụ",
            "role",
            ["Quản lý", "Bán hàng", "Kỹ thuật", "Kế toán", "Kho"],
            data[2] if data else "Bán hàng"
        )
        self.add_field("SĐT", "phone", data[3] if data else "")
        self.add_field("Email", "email", data[4] if data else "")
        self.add_field("Lương", "salary", str(data[5]) if data else "")
        self.add_select(
            "Trạng thái",
            "status",
            ["Đang làm", "Nghỉ phép", "Đã nghỉ"],
            data[6] if data else "Đang làm"
        )
        self.add_save_button(self.save)

    def save(self):
        try:
            v = self.values()

            name = v["name"].strip()
            role = v["role"].strip()
            phone = v["phone"].strip()
            email = v["email"].strip()
            salary_text = v["salary"].strip()
            status = v["status"].strip()

            # ===== VALIDATE HỌ TÊN =====
            if not name:
                messagebox.showwarning("Thiếu thông tin", "Vui lòng nhập họ tên nhân viên!")
                return

            if len(name) < 2:
                messagebox.showwarning("Sai dữ liệu", "Họ tên phải có ít nhất 2 ký tự!")
                return

            # ===== VALIDATE CHỨC VỤ =====
            if not role:
                messagebox.showwarning("Thiếu thông tin", "Vui lòng chọn chức vụ!")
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
            if not email:
                messagebox.showwarning("Thiếu thông tin", "Vui lòng nhập email nhân viên!")
                return

            email_pattern = r"^[\w\.-]+@[\w\.-]+\.\w+$"
            if not re.match(email_pattern, email):
                messagebox.showwarning("Sai dữ liệu", "Email không đúng định dạng!")
                return

            # ===== VALIDATE LƯƠNG =====
            if not salary_text:
                messagebox.showwarning("Thiếu thông tin", "Vui lòng nhập lương!")
                return

            try:
                salary = float(salary_text)
            except ValueError:
                messagebox.showwarning("Sai dữ liệu", "Lương phải là số!")
                return

            if salary < 0:
                messagebox.showwarning("Sai dữ liệu", "Lương không được âm!")
                return

            # ===== VALIDATE TRẠNG THÁI =====
            if not status:
                status = "Đang làm"

            payload = (name, role, phone, email, salary, status)

            if self.employee_id:
                self.db.update_employee(self.employee_id, payload)
            else:
                self.db.add_employee(payload)

            self.success()

        except Exception as e:
            messagebox.showerror("Lỗi", f"Không thể lưu nhân viên: {e}")