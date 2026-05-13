import tkinter as tk
from tkinter import messagebox
from ui.base_form import BaseForm


class OrderForm(BaseForm):
    def __init__(self, root, db, order_id=None, on_success=None):
        super().__init__(root, "Đơn hàng", db, on_success)
        self.order_id = order_id
        self.root = root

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

            try:
                self.db.conn.execute(
                    "ALTER TABLE installment_tracking ADD COLUMN prepay_percent INTEGER DEFAULT 30"
                )
            except:
                pass

            try:
                self.db.conn.execute(
                    "ALTER TABLE installment_tracking ADD COLUMN interest_rate REAL DEFAULT 1.5"
                )
            except:
                pass

            self.db.conn.commit()
        except:
            pass

        data = db.get_by_id("orders", order_id) if order_id else None

        cus_list = [f"{c[0]} - {c[1]}" for c in db.get_customers()]
        def_cus = next((c for c in cus_list if c.startswith(f"{data[1]} -")), "") if data else ""

        dev_list = []
        self.dev_prices = {}
        self.dev_stocks = {}

        for d in db.get_devices():
            dev_list.append(f"{d[0]} - {d[1]} - {d[7]:,.0f}đ - Tồn {d[8]}")
            self.dev_prices[d[0]] = d[7]
            self.dev_stocks[d[0]] = int(d[8]) if d[8] else 0

        def_dev = next((d for d in dev_list if d.startswith(f"{data[2]} -")), "") if data else ""

        self.add_select("Khách hàng", "customer", cus_list, def_cus)
        self.add_select("Thiết bị", "device", dev_list, def_dev)
        self.add_field("Số lượng", "qty", str(data[3]) if data else "1")
        self.add_select(
            "Thanh toán",
            "payment",
            ["Tiền mặt", "Chuyển khoản", "Trả góp", "Quẹt thẻ"],
            data[5] if data else "Tiền mặt"
        )
        self.add_select(
            "Trạng thái",
            "status",
            ["Đang xử lý", "Đã thanh toán", "Đã hủy"],
            data[6] if data else "Đã thanh toán"
        )

        def_prepay, def_months, def_interest = "30", "12", "1.5"

        if data and data[5] == "Trả góp" and self.order_id:
            cur = self.db.conn.cursor()
            cur.execute("""
                SELECT total_months, prepay_percent, interest_rate
                FROM installment_tracking
                WHERE order_id=?
            """, (self.order_id,))

            track = cur.fetchone()
            if track:
                def_months = str(track[0])
                def_prepay = str(track[1])
                def_interest = str(track[2]) if track[2] is not None else "1.5"

        self.add_select(
            "Mức đưa trước % (Nếu Trả góp)",
            "prepay",
            ["0", "10", "20", "30", "40", "50", "60", "70", "80"],
            def_prepay
        )

        self.add_select(
            "Kỳ hạn tháng (Nếu Trả góp)",
            "months",
            ["3", "6", "9", "12", "18", "24"],
            def_months
        )

        self.add_field("Lãi suất (%/tháng)", "interest", def_interest)

        self.add_save_button(self.save)

        self.popup = None
        for w in self.root.winfo_children():
            if isinstance(w, tk.Toplevel):
                self.popup = w

        self.save_btn = None
        self.lbl_preview = None

        if self.popup:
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
                text = child.cget("text")
                if "Lưu" in text:
                    return child
            except:
                pass

            result = self.find_save_button(child)
            if result:
                return result

        return None

    def auto_calculate_preview(self):
        if not self.popup or not self.popup.winfo_exists():
            return

        try:
            v = self.values()

            if v.get("payment") == "Trả góp" and v.get("device") and v.get("qty"):
                dev_id = int(v["device"].split(" - ")[0])
                qty = int(v["qty"])
                price = float(self.dev_prices.get(dev_id, 0))

                prepay_percent = int(v.get("prepay", 0))
                months = int(v.get("months", 12))
                interest_rate = float(v.get("interest", 1.5))

                total_amount = price * qty
                prepay_amount = total_amount * (prepay_percent / 100)
                loan_principal = total_amount - prepay_amount

                total_interest = loan_principal * (interest_rate / 100) * months
                monthly_payment = (loan_principal + total_interest) / months if months > 0 else 0
                total_payable = prepay_amount + loan_principal + total_interest

                preview_text = (
                    f"Đưa trước ({prepay_percent}%): {prepay_amount:,.0f}đ\n"
                    f"Còn lại: {loan_principal:,.0f}đ\n"
                     f"Lãi ({interest_rate}%/tháng): {total_interest:,.0f}đ\n"
                    f"Góp/tháng: {monthly_payment:,.0f}đ\n"
                    f"Tổng phải trả: {total_payable:,.0f}đ"
                ).replace(",", ".")

                self.lbl_preview.config(
                    text=preview_text,
                    fg="#10b981",
                    justify="left",
                    anchor="w"
                )

                if not self.lbl_preview.winfo_ismapped():
                    try:
                        self.lbl_preview.pack(
                            fill=tk.X,
                            padx=0,
                            pady=(8, 8),
                            before=self.save_btn
                        )
                    except:
                        self.lbl_preview.pack(
                            fill=tk.X,
                            padx=25,
                            pady=(8, 8)
                        )

            else:
                if self.lbl_preview:
                    self.lbl_preview.pack_forget()

        except:
            pass

        self.popup.after(300, self.auto_calculate_preview)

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

    def save(self):
        try:
            v = self.values()

            customer_text = v.get("customer", "").strip()
            device_text = v.get("device", "").strip()
            qty_text = v.get("qty", "").strip()
            payment = v.get("payment", "").strip()
            status = v.get("status", "").strip()
            prepay_text = v.get("prepay", "").strip()
            months_text = v.get("months", "").strip()
            interest_text = v.get("interest", "").strip()

            if not customer_text:
                messagebox.showwarning("Thiếu thông tin", "Vui lòng chọn khách hàng!")
                return

            if not device_text:
                messagebox.showwarning("Thiếu thông tin", "Vui lòng chọn thiết bị!")
                return

            if not qty_text:
                messagebox.showwarning("Thiếu thông tin", "Vui lòng nhập số lượng!")
                return

            try:
                cus_id = int(customer_text.split(" - ")[0])
            except Exception:
                messagebox.showwarning("Sai dữ liệu", "Khách hàng không hợp lệ!")
                return

            try:
                dev_id = int(device_text.split(" - ")[0])
            except Exception:
                messagebox.showwarning("Sai dữ liệu", "Thiết bị không hợp lệ!")
                return

            try:
                qty = int(qty_text)
            except ValueError:
                messagebox.showwarning("Sai dữ liệu", "Số lượng phải là số nguyên!")
                return

            if qty <= 0:
                messagebox.showwarning("Sai số lượng", "Số lượng phải lớn hơn 0!")
                return

            valid_payments = ["Tiền mặt", "Chuyển khoản", "Trả góp", "Quẹt thẻ"]
            valid_statuses = ["Đang xử lý", "Đã thanh toán", "Đã hủy"]

            if payment not in valid_payments:
                messagebox.showwarning("Sai dữ liệu", "Phương thức thanh toán không hợp lệ!")
                return

            if status not in valid_statuses:
                messagebox.showwarning("Sai dữ liệu", "Trạng thái đơn hàng không hợp lệ!")
                return

            prepay = None
            months = None
            interest_rate = None

            if payment == "Trả góp":
                if not prepay_text:
                    messagebox.showwarning("Thiếu thông tin", "Vui lòng chọn mức đưa trước!")
                    return

                if not months_text:
                    messagebox.showwarning("Thiếu thông tin", "Vui lòng chọn kỳ hạn trả góp!")
                    return

                if not interest_text:
                    messagebox.showwarning("Thiếu thông tin", "Vui lòng nhập lãi suất!")
                    return

                try:
                    prepay = int(prepay_text)
                    months = int(months_text)
                    interest_rate = float(interest_text)
                except ValueError:
                    messagebox.showwarning("Sai dữ liệu", "Mức đưa trước, kỳ hạn và lãi suất phải là số!")
                    return

                if prepay < 0 or prepay > 80:
                    messagebox.showwarning("Sai dữ liệu", "Mức đưa trước phải từ 0% đến 80%!")
                    return

                if months not in [3, 6, 9, 12, 18, 24]:
                    messagebox.showwarning("Sai dữ liệu", "Kỳ hạn trả góp không hợp lệ!")
                    return

                if interest_rate < 0:
                    messagebox.showwarning("Sai dữ liệu", "Lãi suất không được âm!")
                    return

            if dev_id not in self.dev_prices:
                messagebox.showerror("Lỗi", "Không tìm thấy giá thiết bị!")
                return

            price = self.dev_prices[dev_id]
            total_money = price * qty

            new_order_needs_stock = status != "Đã hủy"

            cur = self.db.conn.cursor()
            oid = None

            if self.order_id:
                old_order = self.db.get_by_id("orders", self.order_id)

                if not old_order:
                    messagebox.showerror("Lỗi", "Không tìm thấy đơn hàng cần sửa!")
                    return

                old_dev_id = old_order[2]
                old_qty = int(old_order[3])
                old_status = old_order[6]

                old_order_used_stock = old_status != "Đã hủy"

                cur.execute("SELECT stock FROM devices WHERE id=?", (dev_id,))
                row = cur.fetchone()

                if not row:
                    messagebox.showerror("Lỗi", "Không tìm thấy thiết bị!")
                    return

                current_stock = int(row[0])
                available_stock = current_stock

                if old_order_used_stock and old_dev_id == dev_id:
                    available_stock += old_qty

                if new_order_needs_stock and qty > available_stock:
                    messagebox.showwarning(
                        "Không đủ hàng",
                        f"Thiết bị này chỉ còn {available_stock} chiếc có thể bán.\n"
                        f"Không đủ để sửa đơn thành {qty} chiếc."
                    )
                    return

                if old_order_used_stock and old_dev_id:
                    cur.execute(
                        "UPDATE devices SET stock = stock + ? WHERE id=?",
                        (old_qty, old_dev_id)
                    )
                    self.update_device_stock_status(cur, old_dev_id)

                if new_order_needs_stock:
                    cur.execute(
                        "UPDATE devices SET stock = stock - ? WHERE id=?",
                        (qty, dev_id)
                    )
                    self.update_device_stock_status(cur, dev_id)

                cur.execute("""
                    UPDATE orders
                    SET customer_id=?, device_id=?, quantity=?, total=?, payment_method=?, status=?
                    WHERE id=?
                """, (cus_id, dev_id, qty, total_money, payment, status, self.order_id))

                oid = self.order_id

            else:
                cur.execute("SELECT stock FROM devices WHERE id=?", (dev_id,))
                row = cur.fetchone()

                if not row:
                    messagebox.showerror("Lỗi", "Không tìm thấy thiết bị!")
                    return

                current_stock = int(row[0])

                if new_order_needs_stock and qty > current_stock:
                    messagebox.showwarning(
                        "Hết hàng",
                        f"Thiết bị này chỉ còn {current_stock} chiếc trong kho.\n"
                        f"Không đủ số lượng để tạo đơn hàng."
                    )
                    return

                cur.execute("""
                    INSERT INTO orders
                    (customer_id, device_id, quantity, total, payment_method, status, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, datetime('now'))
                """, (cus_id, dev_id, qty, total_money, payment, status))

                oid = cur.lastrowid

                if new_order_needs_stock:
                    cur.execute(
                        "UPDATE devices SET stock = stock - ? WHERE id=?",
                        (qty, dev_id)
                    )
                    self.update_device_stock_status(cur, dev_id)

            self.db.conn.commit()

            if payment == "Trả góp" and oid:
                cur.execute(
                    "SELECT order_id FROM installment_tracking WHERE order_id=?",
                    (oid,)
                )

                if cur.fetchone():
                    cur.execute("""
                        UPDATE installment_tracking
                        SET total_months=?, prepay_percent=?, interest_rate=?
                        WHERE order_id=?
                    """, (months, prepay, interest_rate, oid))
                else:
                    cur.execute("""
                        INSERT INTO installment_tracking
                        (order_id, total_months, paid_months, prepay_percent, interest_rate)
                        VALUES (?, ?, 0, ?, ?)
                    """, (oid, months, prepay, interest_rate))

                self.db.conn.commit()

            else:
                if oid:
                    cur.execute(
                        "DELETE FROM installment_tracking WHERE order_id=?",
                        (oid,)
                    )
                    self.db.conn.commit()

            self.success()

        except Exception as e:
            self.db.conn.rollback()
            messagebox.showerror("Lỗi", f"Không thể lưu đơn hàng. Chi tiết: {e}")