import tkinter as tk
from tkinter import messagebox

from ui.base_form import BaseForm


class OrderForm(BaseForm):
    PAYMENT_METHODS = ["Tiền mặt", "Chuyển khoản", "Trả góp", "Quẹt thẻ"]
    ORDER_STATUSES = ["Đang xử lý", "Đã thanh toán", "Đã hủy"]
    PREPAY_OPTIONS = ["0", "10", "20", "30", "40", "50", "60", "70", "80"]
    MONTH_OPTIONS = ["3", "6", "9", "12", "18", "24"]

    def __init__(self, root, db, order_id=None, on_success=None):
        super().__init__(root, "Đơn hàng", db, on_success)

        self.root = root
        self.order_id = order_id
        self.dev_prices = {}
        self.dev_stocks = {}
        self.popup = None
        self.save_btn = None
        self.lbl_preview = None

        self.ensure_installment_table()
        self.old_order = db.get_by_id("orders", order_id) if order_id else None

        self.build_fields()
        self.add_save_button(self.save)
        self.setup_popup_preview()

    # ==========================================================
    # DATABASE SETUP
    # ==========================================================

    def ensure_installment_table(self):
        try:
            self.db.conn.execute("""
                CREATE TABLE IF NOT EXISTS installment_tracking (
                    order_id INTEGER PRIMARY KEY,
                    total_months INTEGER,
                    paid_months INTEGER,
                    prepay_percent INTEGER DEFAULT 30,
                    interest_rate REAL DEFAULT 1.5
                )
            """)

            self.try_add_column(
                "installment_tracking",
                "prepay_percent",
                "INTEGER DEFAULT 30"
            )
            self.try_add_column(
                "installment_tracking",
                "interest_rate",
                "REAL DEFAULT 1.5"
            )

            self.db.conn.commit()

        except Exception:
            pass

    def try_add_column(self, table, column, column_type):
        try:
            self.db.conn.execute(
                f"ALTER TABLE {table} ADD COLUMN {column} {column_type}"
            )
        except Exception:
            pass

    # ==========================================================
    # UI
    # ==========================================================

    def build_fields(self):
        customer_list = self.get_customer_options()
        device_list = self.get_device_options()

        default_customer = self.get_default_customer(customer_list)
        default_device = self.get_default_device(device_list)
        default_prepay, default_months, default_interest = self.get_default_installment_values()

        self.add_select("Khách hàng", "customer", customer_list, default_customer)
        self.add_select("Thiết bị", "device", device_list, default_device)
        self.add_field("Số lượng", "qty", str(self.old_order[3]) if self.old_order else "1")

        self.add_select(
            "Thanh toán",
            "payment",
            self.PAYMENT_METHODS,
            self.old_order[5] if self.old_order else "Tiền mặt"
        )

        self.add_select(
            "Trạng thái",
            "status",
            self.ORDER_STATUSES,
            self.old_order[6] if self.old_order else "Đã thanh toán"
        )

        self.add_select(
            "Mức đưa trước % (Nếu Trả góp)",
            "prepay",
            self.PREPAY_OPTIONS,
            default_prepay
        )

        self.add_select(
            "Kỳ hạn tháng (Nếu Trả góp)",
            "months",
            self.MONTH_OPTIONS,
            default_months
        )

        self.add_field("Lãi suất (%/tháng)", "interest", default_interest)

    def get_customer_options(self):
        return [
            f"{customer[0]} - {customer[1]}"
            for customer in self.db.get_customers()
        ]

    def get_device_options(self):
        device_options = []

        for device in self.db.get_devices():
            device_id = device[0]
            device_name = device[1]
            sale_price = float(device[7])
            stock = int(device[8]) if device[8] else 0

            device_options.append(
                f"{device_id} - {device_name} - {sale_price:,.0f}đ - Tồn {stock}"
            )

            self.dev_prices[device_id] = sale_price
            self.dev_stocks[device_id] = stock

        return device_options

    def get_default_customer(self, customer_list):
        if not self.old_order:
            return ""

        customer_id = self.old_order[1]
        return next(
            (item for item in customer_list if item.startswith(f"{customer_id} -")),
            ""
        )

    def get_default_device(self, device_list):
        if not self.old_order:
            return ""

        device_id = self.old_order[2]
        return next(
            (item for item in device_list if item.startswith(f"{device_id} -")),
            ""
        )

    def get_default_installment_values(self):
        default_prepay = "30"
        default_months = "12"
        default_interest = "1.5"

        if not self.old_order or self.old_order[5] != "Trả góp" or not self.order_id:
            return default_prepay, default_months, default_interest

        try:
            cur = self.db.conn.cursor()
            cur.execute("""
                SELECT total_months, prepay_percent, interest_rate
                FROM installment_tracking
                WHERE order_id=?
            """, (self.order_id,))

            track = cur.fetchone()

            if track:
                default_months = str(track[0])
                default_prepay = str(track[1])
                default_interest = str(track[2]) if track[2] is not None else "1.5"

        except Exception:
            pass

        return default_prepay, default_months, default_interest

    def setup_popup_preview(self):
        for widget in self.root.winfo_children():
            if isinstance(widget, tk.Toplevel):
                self.popup = widget

        if not self.popup:
            return

        self.popup.geometry("520x820")
        self.popup.minsize(520, 820)

        self.save_btn = self.find_save_button(self.popup)
        preview_parent = self.save_btn.master if self.save_btn else self.popup

        self.lbl_preview = tk.Label(
            preview_parent,
            text="",
            bg="#0d0e18",
            fg="#10b981",
            font=("Segoe UI", 10, "bold"),
            justify="left",
            anchor="w"
        )

        self.popup.after(200, self.auto_calculate_preview)

    def find_save_button(self, widget):
        for child in widget.winfo_children():
            try:
                if "Lưu" in child.cget("text"):
                    return child
            except Exception:
                pass

            result = self.find_save_button(child)

            if result:
                return result

        return None

    # ==========================================================
    # PREVIEW TRẢ GÓP
    # ==========================================================

    def auto_calculate_preview(self):
        if not self.popup or not self.popup.winfo_exists():
            return

        try:
            values = self.values()

            if values.get("payment") == "Trả góp" and values.get("device") and values.get("qty"):
                preview_text = self.build_installment_preview(values)

                self.lbl_preview.config(
                    text=preview_text,
                    fg="#10b981",
                    justify="left",
                    anchor="w"
                )

                self.show_preview_label()
            else:
                self.hide_preview_label()

        except Exception:
            pass

        self.popup.after(300, self.auto_calculate_preview)

    def build_installment_preview(self, values):
        device_id = self.parse_option_id(values["device"])
        qty = int(values["qty"])
        price = float(self.dev_prices.get(device_id, 0))

        prepay_percent = int(values.get("prepay", 0))
        months = int(values.get("months", 12))
        interest_rate = float(values.get("interest", 1.5))

        total_amount = price * qty
        prepay_amount, loan_principal, total_interest, monthly_payment, total_payable = (
            self.calculate_installment(total_amount, prepay_percent, months, interest_rate)
        )

        return (
            f"Đưa trước ({prepay_percent}%): {self.format_money(prepay_amount)}\n"
            f"Còn lại: {self.format_money(loan_principal)}\n"
            f"Lãi ({interest_rate}%/tháng): {self.format_money(total_interest)}\n"
            f"Góp/tháng: {self.format_money(monthly_payment)}\n"
            f"Tổng phải trả: {self.format_money(total_payable)}"
        )

    def show_preview_label(self):
        if not self.lbl_preview or self.lbl_preview.winfo_ismapped():
            return

        try:
            self.lbl_preview.pack(
                fill=tk.X,
                padx=0,
                pady=(8, 8),
                before=self.save_btn
            )
        except Exception:
            self.lbl_preview.pack(
                fill=tk.X,
                padx=25,
                pady=(8, 8)
            )

    def hide_preview_label(self):
        if self.lbl_preview:
            self.lbl_preview.pack_forget()

    def calculate_installment(self, total, prepay_percent, months, interest_rate):
        prepay_amount = total * (prepay_percent / 100)
        loan_principal = total - prepay_amount
        total_interest = loan_principal * (interest_rate / 100) * months
        monthly_payment = (loan_principal + total_interest) / months if months > 0 else 0
        total_payable = prepay_amount + loan_principal + total_interest

        return prepay_amount, loan_principal, total_interest, monthly_payment, total_payable

    # ==========================================================
    # VALIDATION
    # ==========================================================

    def validate_basic_fields(self, customer_text, device_text, qty_text):
        if not customer_text:
            messagebox.showwarning("Thiếu thông tin", "Vui lòng chọn khách hàng!")
            return False

        if not device_text:
            messagebox.showwarning("Thiếu thông tin", "Vui lòng chọn thiết bị!")
            return False

        if not qty_text:
            messagebox.showwarning("Thiếu thông tin", "Vui lòng nhập số lượng!")
            return False

        return True

    def validate_payment_status(self, payment, status):
        if payment not in self.PAYMENT_METHODS:
            messagebox.showwarning("Sai dữ liệu", "Phương thức thanh toán không hợp lệ!")
            return False

        if status not in self.ORDER_STATUSES:
            messagebox.showwarning("Sai dữ liệu", "Trạng thái đơn hàng không hợp lệ!")
            return False

        return True

    def validate_installment_fields(self, payment, prepay_text, months_text, interest_text):
        if payment != "Trả góp":
            return True, None, None, None

        if not prepay_text:
            messagebox.showwarning("Thiếu thông tin", "Vui lòng chọn mức đưa trước!")
            return False, None, None, None

        if not months_text:
            messagebox.showwarning("Thiếu thông tin", "Vui lòng chọn kỳ hạn trả góp!")
            return False, None, None, None

        if not interest_text:
            messagebox.showwarning("Thiếu thông tin", "Vui lòng nhập lãi suất!")
            return False, None, None, None

        try:
            prepay = int(prepay_text)
            months = int(months_text)
            interest_rate = float(interest_text)
        except ValueError:
            messagebox.showwarning(
                "Sai dữ liệu",
                "Mức đưa trước, kỳ hạn và lãi suất phải là số!"
            )
            return False, None, None, None

        if prepay < 0 or prepay > 80:
            messagebox.showwarning("Sai dữ liệu", "Mức đưa trước phải từ 0% đến 80%!")
            return False, None, None, None

        if months not in [3, 6, 9, 12, 18, 24]:
            messagebox.showwarning("Sai dữ liệu", "Kỳ hạn trả góp không hợp lệ!")
            return False, None, None, None

        if interest_rate < 0:
            messagebox.showwarning("Sai dữ liệu", "Lãi suất không được âm!")
            return False, None, None, None

        return True, prepay, months, interest_rate

    def parse_option_id(self, text):
        try:
            return int(text.split(" - ")[0])
        except Exception:
            return None

    def parse_quantity(self, qty_text):
        try:
            qty = int(qty_text)
        except ValueError:
            messagebox.showwarning("Sai dữ liệu", "Số lượng phải là số nguyên!")
            return None

        if qty <= 0:
            messagebox.showwarning("Sai số lượng", "Số lượng phải lớn hơn 0!")
            return None

        return qty

    # ==========================================================
    # STOCK
    # ==========================================================

    def update_device_stock_status(self, cur, device_id):
        cur.execute("""
            UPDATE devices
            SET status =
                CASE
                    WHEN stock <= 0 THEN 'Hết hàng'
                    WHEN stock <= 5 THEN 'Sắp hết'
                    ELSE 'Còn hàng'
                END
            WHERE id=?
        """, (device_id,))

    def get_current_stock(self, cur, device_id):
        cur.execute("SELECT stock FROM devices WHERE id=?", (device_id,))
        row = cur.fetchone()

        if not row:
            return None

        return int(row[0])

    def check_stock_for_new_order(self, cur, device_id, qty, needs_stock):
        current_stock = self.get_current_stock(cur, device_id)

        if current_stock is None:
            messagebox.showerror("Lỗi", "Không tìm thấy thiết bị!")
            return False

        if needs_stock and qty > current_stock:
            messagebox.showwarning(
                "Hết hàng",
                f"Thiết bị này chỉ còn {current_stock} chiếc trong kho.\n"
                f"Không đủ số lượng để tạo đơn hàng."
            )
            return False

        return True

    def check_stock_for_update(self, cur, old_order, new_device_id, new_qty, needs_stock):
        old_device_id = old_order[2]
        old_qty = int(old_order[3])
        old_status = old_order[6]
        old_used_stock = old_status != "Đã hủy"

        current_stock = self.get_current_stock(cur, new_device_id)

        if current_stock is None:
            messagebox.showerror("Lỗi", "Không tìm thấy thiết bị!")
            return False

        available_stock = current_stock

        if old_used_stock and old_device_id == new_device_id:
            available_stock += old_qty

        if needs_stock and new_qty > available_stock:
            messagebox.showwarning(
                "Không đủ hàng",
                f"Thiết bị này chỉ còn {available_stock} chiếc có thể bán.\n"
                f"Không đủ để sửa đơn thành {new_qty} chiếc."
            )
            return False

        return True

    def restore_old_stock(self, cur, old_order):
        old_device_id = old_order[2]
        old_qty = int(old_order[3])
        old_status = old_order[6]

        if old_status == "Đã hủy" or not old_device_id:
            return

        cur.execute(
            "UPDATE devices SET stock = stock + ? WHERE id=?",
            (old_qty, old_device_id)
        )
        self.update_device_stock_status(cur, old_device_id)

    def subtract_new_stock(self, cur, device_id, qty, needs_stock):
        if not needs_stock:
            return

        cur.execute(
            "UPDATE devices SET stock = stock - ? WHERE id=?",
            (qty, device_id)
        )
        self.update_device_stock_status(cur, device_id)

    # ==========================================================
    # SAVE
    # ==========================================================

    def save(self):
        try:
            values = self.values()
            parsed = self.parse_and_validate_values(values)

            if not parsed:
                return

            cur = self.db.conn.cursor()

            if self.order_id:
                order_id = self.update_order(cur, parsed)
            else:
                order_id = self.create_order(cur, parsed)

            self.db.conn.commit()
            self.save_installment_info(cur, order_id, parsed)
            self.write_order_log(order_id, parsed)
            self.success()

        except Exception as e:
            self.db.conn.rollback()
            messagebox.showerror("Lỗi", f"Không thể lưu đơn hàng. Chi tiết: {e}")

    def parse_and_validate_values(self, values):
        customer_text = values.get("customer", "").strip()
        device_text = values.get("device", "").strip()
        qty_text = values.get("qty", "").strip()
        payment = values.get("payment", "").strip()
        status = values.get("status", "").strip()
        prepay_text = values.get("prepay", "").strip()
        months_text = values.get("months", "").strip()
        interest_text = values.get("interest", "").strip()

        if not self.validate_basic_fields(customer_text, device_text, qty_text):
            return None

        customer_id = self.parse_option_id(customer_text)
        device_id = self.parse_option_id(device_text)

        if customer_id is None:
            messagebox.showwarning("Sai dữ liệu", "Khách hàng không hợp lệ!")
            return None

        if device_id is None:
            messagebox.showwarning("Sai dữ liệu", "Thiết bị không hợp lệ!")
            return None

        qty = self.parse_quantity(qty_text)

        if qty is None:
            return None

        if not self.validate_payment_status(payment, status):
            return None

        valid_installment, prepay, months, interest_rate = self.validate_installment_fields(
            payment,
            prepay_text,
            months_text,
            interest_text
        )

        if not valid_installment:
            return None

        if device_id not in self.dev_prices:
            messagebox.showerror("Lỗi", "Không tìm thấy giá thiết bị!")
            return None

        price = self.dev_prices[device_id]
        total_money = price * qty

        return {
            "customer_id": customer_id,
            "device_id": device_id,
            "qty": qty,
            "payment": payment,
            "status": status,
            "prepay": prepay,
            "months": months,
            "interest_rate": interest_rate,
            "total_money": total_money,
            "customer_text": customer_text,
            "device_text": device_text,
        }

    def create_order(self, cur, data):
        needs_stock = data["status"] != "Đã hủy"

        if not self.check_stock_for_new_order(
            cur,
            data["device_id"],
            data["qty"],
            needs_stock
        ):
            raise ValueError("Không đủ tồn kho để tạo đơn hàng.")

        cur.execute("""
            INSERT INTO orders (
                customer_id, device_id, quantity,
                total, payment_method, status, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, datetime('now'))
        """, (
            data["customer_id"],
            data["device_id"],
            data["qty"],
            data["total_money"],
            data["payment"],
            data["status"]
        ))

        order_id = cur.lastrowid
        self.subtract_new_stock(
            cur,
            data["device_id"],
            data["qty"],
            needs_stock
        )

        return order_id

    def update_order(self, cur, data):
        old_order = self.db.get_by_id("orders", self.order_id)

        if not old_order:
            messagebox.showerror("Lỗi", "Không tìm thấy đơn hàng cần sửa!")
            raise ValueError("Không tìm thấy đơn hàng cần sửa.")

        needs_stock = data["status"] != "Đã hủy"

        if not self.check_stock_for_update(
            cur,
            old_order,
            data["device_id"],
            data["qty"],
            needs_stock
        ):
            raise ValueError("Không đủ tồn kho để sửa đơn hàng.")

        self.restore_old_stock(cur, old_order)
        self.subtract_new_stock(
            cur,
            data["device_id"],
            data["qty"],
            needs_stock
        )

        cur.execute("""
            UPDATE orders
            SET customer_id=?, device_id=?, quantity=?,
                total=?, payment_method=?, status=?
            WHERE id=?
        """, (
            data["customer_id"],
            data["device_id"],
            data["qty"],
            data["total_money"],
            data["payment"],
            data["status"],
            self.order_id
        ))

        return self.order_id

    def save_installment_info(self, cur, order_id, data):
        if data["payment"] != "Trả góp":
            cur.execute(
                "DELETE FROM installment_tracking WHERE order_id=?",
                (order_id,)
            )
            self.db.conn.commit()
            return

        cur.execute(
            "SELECT order_id FROM installment_tracking WHERE order_id=?",
            (order_id,)
        )

        if cur.fetchone():
            cur.execute("""
                UPDATE installment_tracking
                SET total_months=?, prepay_percent=?, interest_rate=?
                WHERE order_id=?
            """, (
                data["months"],
                data["prepay"],
                data["interest_rate"],
                order_id
            ))
        else:
            cur.execute("""
                INSERT INTO installment_tracking (
                    order_id, total_months, paid_months,
                    prepay_percent, interest_rate
                )
                VALUES (?, ?, 0, ?, ?)
            """, (
                order_id,
                data["months"],
                data["prepay"],
                data["interest_rate"]
            ))

        self.db.conn.commit()

    # ==========================================================
    # LOG
    # ==========================================================

    def write_order_log(self, order_id, data):
        customer_name = self.get_display_name(data["customer_text"])
        device_name = self.get_display_name(data["device_text"])

        action = "Sửa đơn hàng" if self.order_id else "Thêm đơn hàng"

        detail = (
            f"Đã {'sửa' if self.order_id else 'tạo'} đơn hàng #{order_id}: "
            f"{customer_name} mua {device_name}, "
            f"SL {data['qty']}, "
            f"tổng {self.format_money(data['total_money'])}, "
            f"thanh toán {data['payment']}, "
            f"trạng thái {data['status']}"
        )

        self.log_action(action, detail)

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

    # ==========================================================
    # HELPERS
    # ==========================================================

    def get_display_name(self, option_text):
        parts = option_text.split(" - ", 1)

        if len(parts) == 2:
            return parts[1]

        return option_text

    def format_money(self, value):
        try:
            return f"{float(value):,.0f}đ".replace(",", ".")
        except Exception:
            return str(value)