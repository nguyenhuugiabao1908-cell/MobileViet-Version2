import os
import tkinter as tk
from tkinter import messagebox, filedialog, ttk
from datetime import datetime

from ui.base_view import BaseView
from forms.order_form import OrderForm


class OrdersView(BaseView):
    PAYMENT_OPTIONS = ["Tất cả", "Tiền mặt", "Chuyển khoản", "Trả góp", "Quẹt thẻ"]
    STATUS_OPTIONS = ["Tất cả", "Đang xử lý", "Đã thanh toán", "Đã hủy"]

    def __init__(self, parent, db, ai=None):
        super().__init__(
            parent,
            db,
            "📦 Quản lý Đơn hàng",
            "Tạo đơn bán thiết bị, phụ kiện và cập nhật tồn kho",
            ai
        )

        self.search_var, self.toolbar = self.create_toolbar(
            self.content,
            add_cmd=self.add_item,
            edit_cmd=self.edit_item,
            delete_cmd=self.delete_item,
            refresh_cmd=self.load_data
        )

        self.add_invoice_button()
        self.build_filter_bar()
        self.build_table()

        self.search_var.trace_add("write", lambda *_: self.load_data())
        self.payment_filter.trace_add("write", lambda *_: self.load_data())
        self.status_filter.trace_add("write", lambda *_: self.load_data())

        self.load_data()

    # ==========================================================
    # UI
    # ==========================================================

    def add_invoice_button(self):
        tk.Button(
            self.toolbar,
            text="🧾 Xuất hóa đơn PDF",
            command=self.export_invoice_pdf,
            bg="#10b981",
            fg="white",
            bd=0,
            padx=12,
            pady=5,
            font=("Segoe UI", 9, "bold"),
            cursor="hand2"
        ).pack(side=tk.LEFT, padx=5)

    def build_filter_bar(self):
        filter_frame = tk.Frame(self.content, bg="#0d0e18")
        filter_frame.pack(fill=tk.X, padx=20, pady=(0, 8))

        self.payment_filter = tk.StringVar(value="Tất cả")
        self.status_filter = tk.StringVar(value="Tất cả")

        self.create_filter_combo(
            filter_frame,
            "Thanh toán:",
            self.payment_filter,
            self.PAYMENT_OPTIONS,
            width=18
        )

        self.create_filter_combo(
            filter_frame,
            "Trạng thái:",
            self.status_filter,
            self.STATUS_OPTIONS,
            width=18
        )

        tk.Button(
            filter_frame,
            text="🔄 Xóa lọc",
            command=self.clear_filters,
            bg="#374151",
            fg="white",
            bd=0,
            padx=12,
            pady=4,
            font=("Segoe UI", 9, "bold"),
            cursor="hand2"
        ).pack(side=tk.LEFT)

    def create_filter_combo(self, parent, label, variable, values, width=18):
        tk.Label(
            parent,
            text=label,
            bg="#0d0e18",
            fg="#a7abc3",
            font=("Segoe UI", 9, "bold")
        ).pack(side=tk.LEFT, padx=(0, 5))

        combo = ttk.Combobox(
            parent,
            textvariable=variable,
            values=values,
            state="readonly",
            width=width,
            font=("Segoe UI", 9)
        )
        combo.pack(side=tk.LEFT, padx=(0, 15))

        return combo

    def build_table(self):
        self.tree = self.create_tree(
            self.content,
            (
                "ID",
                "Khách hàng",
                "Thiết bị",
                "Số lượng",
                "Tổng tiền",
                "Thanh toán",
                "Trạng thái",
                "Ngày lập"
            )
        )

        columns = {
            "ID": (50, False, "center"),
            "Khách hàng": (200, True, "w"),
            "Thiết bị": (250, True, "w"),
            "Số lượng": (80, False, "center"),
            "Tổng tiền": (120, False, "center"),
            "Thanh toán": (120, False, "center"),
            "Trạng thái": (120, False, "center"),
            "Ngày lập": (150, False, "center"),
        }

        for name, (width, stretch, anchor) in columns.items():
            self.tree.column(
                name,
                width=width,
                stretch=stretch,
                anchor=anchor
            )

    # ==========================================================
    # DATA
    # ==========================================================

    def clear_filters(self):
        self.payment_filter.set("Tất cả")
        self.status_filter.set("Tất cả")
        self.search_var.set("")
        self.load_data()

    def clear_table(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

    def get_keyword(self, keyword):
        if keyword is None:
            return self.search_var.get().strip().lower()

        return keyword.strip().lower()

    def load_data(self, search_query=None):
        self.clear_table()

        keyword = self.get_keyword(search_query)
        payment_selected = self.payment_filter.get()
        status_selected = self.status_filter.get()

        for row in self.db.get_orders():
            display_row = list(row)

            payment_method = str(display_row[5])
            order_status = str(display_row[6])

            if payment_selected != "Tất cả" and payment_method != payment_selected:
                continue

            if status_selected != "Tất cả" and order_status != status_selected:
                continue

            display_row[4] = self.format_money(display_row[4])

            if keyword:
                row_text = " ".join(str(item).lower() for item in display_row)

                if keyword not in row_text:
                    continue

            self.tree.insert("", tk.END, values=display_row)

    # ==========================================================
    # ACTIONS
    # ==========================================================

    def add_item(self):
        OrderForm(
            self.winfo_toplevel(),
            self.db,
            on_success=self.load_data
        )

    def edit_item(self):
        item_id = self.get_selected_id(self.tree)

        if not item_id:
            messagebox.showwarning("Chú ý", "Vui lòng chọn đơn hàng cần sửa!")
            return

        OrderForm(
            self.winfo_toplevel(),
            self.db,
            order_id=item_id,
            on_success=self.load_data
        )

    def delete_item(self):
        item_id = self.get_selected_id(self.tree)

        if not item_id:
            messagebox.showwarning("Chú ý", "Vui lòng chọn đơn hàng cần xóa!")
            return

        if not messagebox.askyesno(
            "Xác nhận",
            "Bạn có chắc chắn muốn xoá đơn hàng này?"
        ):
            return

        try:
            self.restore_stock_before_delete(item_id)
            self.db.delete("orders", item_id)
            self.load_data()

        except Exception as e:
            self.db.conn.rollback()
            messagebox.showerror(
                "Lỗi",
                f"Không thể xoá đơn hàng.\nChi tiết: {e}"
            )

    def restore_stock_before_delete(self, order_id):
        cur = self.db.conn.cursor()
        order = self.db.get_by_id("orders", order_id)

        if not order:
            return

        device_id = order[2]
        quantity = int(order[3])
        status = order[6]

        if status == "Đã hủy" or not device_id:
            return

        cur.execute(
            "UPDATE devices SET stock = stock + ? WHERE id=?",
            (quantity, device_id)
        )

        self.update_device_stock_status(cur, device_id)
        self.db.conn.commit()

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

    # ==========================================================
    # PDF INVOICE
    # ==========================================================

    def get_selected_order_values(self):
        selected = self.tree.selection()

        if not selected:
            return None

        return self.tree.item(selected[0], "values")

    def get_pdf_font(self):
        try:
            from reportlab.pdfbase import pdfmetrics
            from reportlab.pdfbase.ttfonts import TTFont

            possible_fonts = [
                r"C:\Windows\Fonts\arial.ttf",
                r"C:\Windows\Fonts\segoeui.ttf",
                r"C:\Windows\Fonts\tahoma.ttf",
            ]

            for font_path in possible_fonts:
                if os.path.exists(font_path):
                    pdfmetrics.registerFont(
                        TTFont("VietnameseFont", font_path)
                    )
                    return "VietnameseFont"

        except Exception:
            pass

        return "Helvetica"

    def export_invoice_pdf(self):
        values = self.get_selected_order_values()

        if not values:
            messagebox.showwarning(
                "Chú ý",
                "Vui lòng chọn một đơn hàng trước khi xuất hóa đơn!"
            )
            return

        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.pdfgen import canvas
            from reportlab.lib import colors
        except Exception:
            messagebox.showerror(
                "Thiếu thư viện",
                "Bạn chưa cài thư viện reportlab.\n\n"
                "Mở Terminal và chạy:\n"
                "pip install reportlab"
            )
            return

        order_data = self.parse_order_values(values)

        file_path = filedialog.asksaveasfilename(
            title="Lưu hóa đơn PDF",
            defaultextension=".pdf",
            initialfile=f"hoa_don_DH{int(order_data['order_id']):05d}.pdf",
            filetypes=[("PDF files", "*.pdf")]
        )

        if not file_path:
            return

        try:
            font_name = self.get_pdf_font()
            pdf = canvas.Canvas(file_path, pagesize=A4)
            width, height = A4

            self.draw_pdf_header(pdf, width, height, font_name, order_data)
            self.draw_pdf_title(pdf, width, height, font_name)
            table_y = self.draw_pdf_customer_box(pdf, width, height, font_name, order_data)
            row_y = self.draw_pdf_product_table(pdf, width, table_y, font_name, order_data)
            total_y = self.draw_pdf_total_box(pdf, width, row_y, font_name, order_data)
            heart_y = self.draw_pdf_thank_you_box(pdf, width, total_y, font_name)
            self.draw_pdf_signature(pdf, width, heart_y, font_name)
            self.draw_pdf_footer(pdf, width, font_name)

            pdf.showPage()
            pdf.save()

            self.log_action(
                "Xuất PDF",
                f"Đã xuất hóa đơn PDF cho đơn hàng DH{int(order_data['order_id']):05d}"
            )

            messagebox.showinfo(
                "Thành công",
                f"Đã xuất hóa đơn PDF thành công!\n\n{file_path}"
            )

        except Exception as e:
            messagebox.showerror(
                "Lỗi",
                f"Không thể xuất hóa đơn PDF.\nChi tiết: {e}"
            )

    def parse_order_values(self, values):
        return {
            "order_id": values[0],
            "customer_name": values[1],
            "device_name": values[2],
            "quantity": values[3],
            "total_money": values[4],
            "payment_method": values[5],
            "status": values[6],
            "created_at": values[7],
        }

    def draw_pdf_header(self, pdf, width, height, font_name, order):
        from reportlab.lib import colors

        pdf.setFillColor(colors.HexColor("#7C3AED"))
        pdf.rect(0, height - 95, width, 95, fill=1, stroke=0)

        pdf.setFillColor(colors.white)
        pdf.setFont(font_name, 22)
        pdf.drawString(50, height - 45, "MOBILEVIET")

        pdf.setFont(font_name, 10)
        pdf.drawString(50, height - 65, "Cửa hàng thiết bị di động")
        pdf.drawString(50, height - 80, "Hóa đơn bán hàng")

        pdf.setFont(font_name, 11)
        pdf.drawRightString(
            width - 50,
            height - 50,
            f"Mã hóa đơn: DH{int(order['order_id']):05d}"
        )
        pdf.drawRightString(
            width - 50,
            height - 70,
            f"Ngày xuất: {datetime.now().strftime('%d/%m/%Y %H:%M')}"
        )

    def draw_pdf_title(self, pdf, width, height, font_name):
        from reportlab.lib import colors

        pdf.setFillColor(colors.black)
        pdf.setFont(font_name, 18)
        pdf.drawCentredString(width / 2, height - 135, "HÓA ĐƠN BÁN HÀNG")

    def draw_pdf_customer_box(self, pdf, width, height, font_name, order):
        from reportlab.lib import colors

        y = height - 170

        pdf.setStrokeColor(colors.HexColor("#D1D5DB"))
        pdf.setFillColor(colors.HexColor("#F9FAFB"))
        pdf.roundRect(45, y - 120, width - 90, 120, 8, fill=1, stroke=1)

        pdf.setFillColor(colors.black)
        pdf.setFont(font_name, 10)

        info_x = 65
        info_y = y - 25

        pdf.drawString(info_x, info_y, f"Khách hàng: {order['customer_name']}")
        pdf.drawString(info_x, info_y - 22, f"Ngày lập đơn: {order['created_at']}")
        pdf.drawString(info_x, info_y - 44, f"Phương thức thanh toán: {order['payment_method']}")
        pdf.drawString(info_x, info_y - 66, f"Trạng thái: {order['status']}")

        return y - 155

    def draw_pdf_product_table(self, pdf, width, table_y, font_name, order):
        from reportlab.lib import colors

        pdf.setFillColor(colors.HexColor("#1F2937"))
        pdf.rect(45, table_y, width - 90, 30, fill=1, stroke=0)

        pdf.setFillColor(colors.white)
        pdf.setFont(font_name, 10)
        pdf.drawString(60, table_y + 10, "Sản phẩm")
        pdf.drawString(330, table_y + 10, "Số lượng")
        pdf.drawString(430, table_y + 10, "Thành tiền")

        row_y = table_y - 35

        pdf.setFillColor(colors.black)
        pdf.setFont(font_name, 10)

        display_device = str(order["device_name"])
        if len(display_device) > 42:
            display_device = display_device[:39] + "..."

        pdf.drawString(60, row_y + 10, display_device)
        pdf.drawString(350, row_y + 10, str(order["quantity"]))
        pdf.drawRightString(width - 60, row_y + 10, str(order["total_money"]))

        pdf.setStrokeColor(colors.HexColor("#D1D5DB"))
        pdf.line(45, row_y, width - 45, row_y)

        return row_y

    def draw_pdf_total_box(self, pdf, width, row_y, font_name, order):
        from reportlab.lib import colors

        total_y = row_y - 55

        pdf.setFillColor(colors.HexColor("#EEF2FF"))
        pdf.roundRect(width - 260, total_y - 15, 215, 45, 6, fill=1, stroke=0)

        pdf.setFillColor(colors.black)
        pdf.setFont(font_name, 11)
        pdf.drawString(width - 245, total_y + 2, "Tổng thanh toán:")

        pdf.setFillColor(colors.HexColor("#EF4444"))
        pdf.setFont(font_name, 14)
        pdf.drawRightString(width - 60, total_y + 2, str(order["total_money"]))

        return total_y

    def draw_pdf_thank_you_box(self, pdf, width, total_y, font_name):
        from reportlab.lib import colors

        heart_y = total_y - 105

        pdf.setFillColor(colors.HexColor("#FFF1F2"))
        pdf.roundRect(70, heart_y - 5, width - 140, 78, 12, fill=1, stroke=0)

        pdf.setFillColor(colors.HexColor("#FB7185"))
        pdf.setFont(font_name, 25)
        pdf.drawCentredString(width / 2, heart_y + 40, "♥  ♥  ♥")

        pdf.setFillColor(colors.HexColor("#9F1239"))
        pdf.setFont(font_name, 12)
        pdf.drawCentredString(
            width / 2,
            heart_y + 18,
            "Cảm ơn quý khách đã tin tưởng và mua hàng!"
        )
        pdf.drawCentredString(
            width / 2,
            heart_y + 1,
            "MobileViet kính chúc quý khách một ngày tốt lành."
        )

        return heart_y

    def draw_pdf_signature(self, pdf, width, heart_y, font_name):
        from reportlab.lib import colors

        sign_y = heart_y - 90

        pdf.setFillColor(colors.black)
        pdf.setFont(font_name, 11)
        pdf.drawCentredString(150, sign_y, "Khách hàng")
        pdf.drawCentredString(width - 150, sign_y, "Cửa hàng")

        pdf.setFont(font_name, 9)
        pdf.setFillColor(colors.HexColor("#6B7280"))
        pdf.drawCentredString(150, sign_y - 18, "(Ký và ghi rõ họ tên)")
        pdf.drawCentredString(width - 150, sign_y - 18, "(Ký và ghi rõ họ tên)")

        pdf.setStrokeColor(colors.HexColor("#D1D5DB"))
        pdf.line(80, sign_y - 80, 220, sign_y - 80)
        pdf.line(width - 220, sign_y - 80, width - 80, sign_y - 80)

    def draw_pdf_footer(self, pdf, width, font_name):
        from reportlab.lib import colors

        footer_y = 55

        pdf.setFont(font_name, 9)
        pdf.setFillColor(colors.HexColor("#6B7280"))
        pdf.drawString(
            55,
            footer_y,
            "Hóa đơn được tạo từ phần mềm quản lý MobileViet."
        )
        pdf.drawRightString(
            width - 55,
            footer_y,
            "MobileViet - Quản lý cửa hàng"
        )

    # ==========================================================
    # HELPERS
    # ==========================================================

    def format_money(self, value):
        try:
            return f"{float(value):,.0f}đ".replace(",", ".")
        except Exception:
            return str(value)

    def get_current_user_name(self):
        return getattr(self.winfo_toplevel(), "user_name", "Không rõ")

    def get_current_user_role(self):
        return getattr(self.winfo_toplevel(), "user_role", "Không rõ")

    def log_action(self, action, detail):
        try:
            self.db.add_system_log(
                self.get_current_user_name(),
                self.get_current_user_role(),
                action,
                detail
            )
        except Exception:
            pass