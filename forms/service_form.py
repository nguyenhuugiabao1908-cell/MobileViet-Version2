import tkinter as tk
from tkinter import ttk, messagebox

from ui.base_form import BaseForm


class ServiceForm(BaseForm):
    SERVICE_TYPES = ["Sửa chữa", "Bảo hành"]
    STATUSES = ["Tiếp nhận", "Đang sửa", "Chờ linh kiện", "Hoàn thành", "Đã trả máy"]

    def __init__(
        self,
        root,
        db,
        service_id=None,
        prefill_customer="",
        prefill_device="",
        on_success=None
    ):
        super().__init__(root, "Phiếu bảo hành / sửa chữa", db, on_success)

        self.root = root
        self.db = db
        self.service_id = service_id
        self.prefill_customer = prefill_customer
        self.prefill_device = prefill_device
        self.old_data = db.get_by_id("services", service_id) if service_id else None

        self.customer_options = self.get_customer_options()
        self.cus_cb = None
        self.dev_cb = None
        self.popup = None

        self.build_fields()
        self.add_save_button(self.save)
        self.setup_popup()

    # ==========================================================
    # UI
    # ==========================================================

    def build_fields(self):
        default_customer = self.get_default_customer()
        default_type = self.get_default_service_type()
        default_device = self.get_default_device()

        self.add_select(
            "Khách hàng",
            "customer",
            self.customer_options or ["Chưa có khách hàng"],
            default_customer
        )

        self.add_select(
            "Loại dịch vụ",
            "service_type",
            self.SERVICE_TYPES,
            self.old_data[2] if self.old_data else default_type
        )

        self.add_select(
            "Thiết bị (Chọn máy đã mua hoặc gõ tên máy)",
            "device_name",
            [default_device] if default_device else [""],
            default_device
        )

        self.add_field(
            "Mô tả lỗi",
            "issue",
            self.old_data[4] if self.old_data else ""
        )

        self.add_field(
            "Phí dịch vụ",
            "fee",
            str(self.old_data[5]) if self.old_data else "0"
        )

        self.add_select(
            "Trạng thái",
            "status",
            self.STATUSES,
            self.old_data[6] if self.old_data else "Tiếp nhận"
        )

    def setup_popup(self):
        self.popup = self.find_latest_popup()

        if not self.popup:
            return

        self.popup.geometry("450x600")
        self.popup.after(200, self.setup_combobox_magic)

    def find_latest_popup(self):
        popup = None

        for widget in self.root.winfo_children():
            if isinstance(widget, tk.Toplevel):
                popup = widget

        return popup

    def setup_combobox_magic(self):
        if not self.popup or not self.popup.winfo_exists():
            return

        combos = self.find_comboboxes(self.popup)

        if len(combos) < 4:
            return

        self.cus_cb = combos[0]
        self.dev_cb = combos[2]

        try:
            self.dev_cb.configure(state="normal")
            self.cus_cb.bind("<<ComboboxSelected>>", self.load_customer_devices)

            if self.cus_cb.get():
                self.load_customer_devices()
        except Exception:
            pass

    def find_comboboxes(self, parent):
        combos = []

        def walk(widget):
            for child in widget.winfo_children():
                if isinstance(child, ttk.Combobox):
                    combos.append(child)

                walk(child)

        walk(parent)
        return combos

    # ==========================================================
    # DEFAULT DATA
    # ==========================================================

    def get_customer_options(self):
        return [
            f"{customer[0]} - {customer[1]}"
            for customer in self.db.get_customers()
        ]

    def get_default_customer(self):
        if self.old_data:
            customer_id = self.old_data[1]
            return next(
                (
                    item for item in self.customer_options
                    if item.startswith(f"{customer_id} -")
                ),
                ""
            )

        if self.prefill_customer:
            return next(
                (
                    item for item in self.customer_options
                    if self.prefill_customer in item
                ),
                ""
            )

        return ""

    def get_default_service_type(self):
        if self.prefill_device:
            return "Bảo hành"

        return "Sửa chữa"

    def get_default_device(self):
        if self.old_data:
            return self.old_data[3]

        return self.prefill_device

    # ==========================================================
    # CUSTOMER DEVICES
    # ==========================================================

    def load_customer_devices(self, event=None):
        try:
            customer_text = self.cus_cb.get()

            if not customer_text or " - " not in customer_text:
                return

            customer_id = int(customer_text.split(" - ")[0])
            devices = self.db.get_purchased_devices(customer_id)

            if devices:
                self.dev_cb["values"] = devices

                if (
                    not self.dev_cb.get()
                    or self.dev_cb.get() == "(Khách chưa mua máy nào)"
                ):
                    self.dev_cb.set(devices[0])
            else:
                self.dev_cb["values"] = ["(Khách chưa mua máy nào)"]

        except Exception:
            pass

    # ==========================================================
    # VALIDATION
    # ==========================================================

    def parse_customer_id(self, customer_text):
        if not customer_text or " - " not in customer_text:
            messagebox.showwarning("Thiếu thông tin", "Vui lòng chọn khách hàng hợp lệ!")
            return None

        try:
            return int(customer_text.split(" - ")[0])
        except Exception:
            messagebox.showwarning("Sai dữ liệu", "Khách hàng không hợp lệ!")
            return None

    def validate_service_type(self, service_type):
        if service_type not in self.SERVICE_TYPES:
            messagebox.showwarning("Sai dữ liệu", "Loại dịch vụ không hợp lệ!")
            return False

        return True

    def validate_device_name(self, device_name):
        if not device_name:
            messagebox.showwarning("Thiếu thông tin", "Vui lòng nhập hoặc chọn thiết bị!")
            return False

        if device_name == "(Khách chưa mua máy nào)":
            messagebox.showwarning(
                "Thiếu thông tin",
                "Khách chưa có thiết bị đã mua. Vui lòng nhập tên thiết bị thủ công!"
            )
            return False

        return True

    def validate_issue(self, issue):
        if not issue:
            messagebox.showwarning("Thiếu thông tin", "Vui lòng nhập mô tả lỗi!")
            return False

        if len(issue) < 3:
            messagebox.showwarning("Sai dữ liệu", "Mô tả lỗi phải có ít nhất 3 ký tự!")
            return False

        return True

    def parse_fee(self, fee_text):
        try:
            fee = float(str(fee_text).replace(",", "").replace(".", "").strip() or 0)
        except ValueError:
            messagebox.showwarning("Sai dữ liệu", "Phí dịch vụ phải là số!")
            return None

        if fee < 0:
            messagebox.showwarning("Sai dữ liệu", "Phí dịch vụ không được âm!")
            return None

        return fee

    def normalize_status(self, status):
        if status in self.STATUSES:
            return status

        return "Tiếp nhận"

    # ==========================================================
    # SAVE
    # ==========================================================

    def save(self):
        try:
            values = self.values()

            customer_text = values.get("customer", "").strip()
            service_type = values.get("service_type", "").strip()
            device_name = values.get("device_name", "").strip()
            issue = values.get("issue", "").strip()
            fee_text = values.get("fee", "0").strip()
            status = self.normalize_status(values.get("status", "").strip())

            customer_id = self.parse_customer_id(customer_text)

            if customer_id is None:
                return

            if not self.validate_service_type(service_type):
                return

            if not self.validate_device_name(device_name):
                return

            if not self.validate_issue(issue):
                return

            fee = self.parse_fee(fee_text)

            if fee is None:
                return

            payload = (
                customer_id,
                service_type,
                device_name,
                issue,
                fee,
                status
            )

            if self.service_id:
                self.update_service(payload)
            else:
                self.add_service(payload, customer_text)

            self.success()

        except Exception as e:
            messagebox.showerror("Lỗi", f"Không thể lưu phiếu: {e}")

    def add_service(self, payload, customer_text):
        _, service_type, device_name, issue, fee, status = payload
        customer_name = self.get_display_name(customer_text)

        self.db.add_service(payload)

        self.log_action(
            "Thêm phiếu dịch vụ",
            f"Đã thêm phiếu {service_type}: Khách hàng {customer_name}; "
            f"Thiết bị {device_name}; Lỗi {issue}; "
            f"Phí {self.format_money(fee)}; Trạng thái {status}"
        )

    def update_service(self, payload):
        old = self.old_data

        self.db.update_service(self.service_id, payload)

        detail = self.build_update_log_detail(old, payload)
        self.log_action("Sửa phiếu dịch vụ", detail)

    def build_update_log_detail(self, old, payload):
        customer_id, service_type, device_name, issue, fee, status = payload

        if not old:
            return f"Đã sửa phiếu dịch vụ #{self.service_id}"

        comparisons = [
            ("Khách hàng ID", old[1], customer_id),
            ("Loại dịch vụ", old[2], service_type),
            ("Thiết bị", old[3], device_name),
            ("Mô tả lỗi", old[4], issue),
            ("Phí dịch vụ", float(old[5]), fee),
            ("Trạng thái", old[6], status),
        ]

        changes = []

        for label, old_value, new_value in comparisons:
            if old_value == new_value:
                continue

            if label == "Phí dịch vụ":
                changes.append(
                    f"{label}: {self.format_money(old_value)} → {self.format_money(new_value)}"
                )
            else:
                changes.append(f"{label}: {old_value} → {new_value}")

        if not changes:
            return f"Đã mở form sửa phiếu dịch vụ #{self.service_id} nhưng không thay đổi dữ liệu"

        return f"Đã sửa phiếu dịch vụ #{self.service_id}: " + "; ".join(changes)

    # ==========================================================
    # HELPERS
    # ==========================================================

    def get_display_name(self, option_text):
        parts = option_text.split(" - ", 1)

        if len(parts) == 2:
            return parts[1]

        return option_text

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