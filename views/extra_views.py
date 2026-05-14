import tkinter as tk
from tkinter import messagebox, ttk, filedialog
from ui.base_view import BaseView
from ui.theme import COLORS
from forms.service_form import ServiceForm
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import datetime 
import os
import shutil
import datetime as dt
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

# ============================================================================
# TAB LỊCH BẢO HÀNH
# ============================================================================
class WarrantyView(BaseView):
    def __init__(self, parent, db, ai=None):
        super().__init__(parent, db, "📅 Lịch bảo hành", "Tra cứu sản phẩm còn bảo hành và tạo phiếu tiếp nhận", ai)
        self.search_var, self.toolbar = self.create_toolbar(self.content, add_cmd=self.create_service_ticket, refresh_cmd=self.load_data)
        for widget in self.toolbar.winfo_children():
            if isinstance(widget, tk.Button):
                text = widget.cget("text")
                if text == "+ Thêm":
                    widget.configure(text="🔧 Tạo phiếu Tiếp nhận", bg="#8b5cf6", fg="white", padx=15, font=("Segoe UI", 9, "bold"))
                elif text in ["Sửa", "Xoá"]:
                    widget.destroy()

        try:
            all_widgets = list(self.toolbar.master.winfo_children()) + list(self.toolbar.winfo_children())
            for w in all_widgets:
                if isinstance(w, tk.Label) and ("Tìm kiếm" in w.cget("text") or "Tìm tên" in w.cget("text")):
                    w.configure(text="Tìm tên KH:")
        except: pass

        self.tree = self.create_tree(self.content, ("ID đơn", "Khách hàng", "Thiết bị", "Ngày bán", "Bảo hành đến", "Trạng thái"))
        self.tree.column("ID đơn", width=80, stretch=tk.NO)
        self.tree.column("Khách hàng", width=250, stretch=tk.YES)
        self.tree.column("Thiết bị", width=300, stretch=tk.YES)
        self.tree.column("Ngày bán", width=180, stretch=tk.NO)
        self.tree.column("Bảo hành đến", width=180, stretch=tk.NO)
        self.tree.column("Trạng thái", width=150, stretch=tk.NO)

        self.load_data()
        self._setup_realtime_search()

    def _setup_realtime_search(self):
        def bind_entry(widget):
            for child in widget.winfo_children():
                if isinstance(child, tk.Entry):
                    child.bind('<KeyRelease>', lambda e: self.load_data(e.widget.get()))
                else: bind_entry(child)
        bind_entry(self.content)

    def load_data(self, search_query=""):
        for i in self.tree.get_children(): self.tree.delete(i)
        search_query = search_query.strip().lower()
        for row in self.db.get_warranty_list():
            if search_query and search_query not in str(row[1]).lower(): continue
            self.tree.insert("", tk.END, values=row)

    def create_service_ticket(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Chú ý", "Vui lòng click chọn một dòng máy trong danh sách trước khi tạo phiếu!")
            return
        values = self.tree.item(selected[0], 'values')
        ServiceForm(self.winfo_toplevel(), self.db, prefill_customer=values[1], prefill_device=values[2], on_success=self.load_data)

# ============================================================================
# TAB TRẢ GÓP
# ============================================================================
class InstallmentsView(BaseView):
    def __init__(self, parent, db, ai=None):
        super().__init__(parent, db, "💳 Quản lý trả góp", "Tính toán khoản vay và theo dõi hồ sơ trả góp", ai)

        # Tạo bảng theo dõi trả góp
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
            self.db.conn.commit()
        except:
            pass

        # Bổ sung cột prepay_percent nếu database cũ chưa có
        try:
            self.db.conn.execute(
                "ALTER TABLE installment_tracking ADD COLUMN prepay_percent INTEGER DEFAULT 30"
            )
            self.db.conn.commit()
        except:
            pass

        # Bổ sung cột interest_rate nếu database cũ chưa có
        try:
            self.db.conn.execute(
                "ALTER TABLE installment_tracking ADD COLUMN interest_rate REAL DEFAULT 1.5"
            )
            self.db.conn.commit()
        except:
            pass

        # Bảng lịch sử thu tiền
        try:
            self.db.conn.execute("""
                CREATE TABLE IF NOT EXISTS installment_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    order_id INTEGER,
                    customer_name TEXT,
                    month_index INTEGER,
                    amount REAL,
                    pay_date DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            self.db.conn.commit()
        except:
            pass

        # =========================
        # KHUNG TÍNH NHANH TRẢ GÓP
        # =========================
        calc_frame = tk.Frame(
            self.content,
            bg="#1a1b2e",
            highlightbackground="#2a2b3d",
            highlightthickness=1
        )
        calc_frame.pack(fill=tk.X, padx=20, pady=10)

        input_frame = tk.Frame(calc_frame, bg="#1a1b2e", padx=20, pady=20)
        input_frame.pack(side=tk.LEFT, fill=tk.Y)

        tk.Label(
            input_frame,
            text="Giá thiết bị (VNĐ):",
            bg="#1a1b2e",
            fg="#a7abc3",
            font=("Segoe UI", 9)
        ).grid(row=0, column=0, sticky="w", pady=5)

        self.price_var = tk.StringVar()
        tk.Entry(
            input_frame,
            textvariable=self.price_var,
            width=22,
            bg="#0d0e18",
            fg="white",
            insertbackground="white",
            bd=0,
            font=("Segoe UI", 11)
        ).grid(row=0, column=1, pady=5, padx=(10, 0), ipady=4)

        tk.Label(
            input_frame,
            text="Trả trước (%):",
            bg="#1a1b2e",
            fg="#a7abc3",
            font=("Segoe UI", 9)
        ).grid(row=1, column=0, sticky="w", pady=5)

        self.prepay_var = tk.StringVar(value="30")
        ttk.Combobox(
            input_frame,
            textvariable=self.prepay_var,
            values=["0", "10", "20", "30", "40", "50", "60", "70", "80"],
            width=20,
            state="readonly",
            font=("Segoe UI", 10)
        ).grid(row=1, column=1, pady=5, padx=(10, 0))

        tk.Label(
            input_frame,
            text="Kỳ hạn (Tháng):",
            bg="#1a1b2e",
            fg="#a7abc3",
            font=("Segoe UI", 9)
        ).grid(row=2, column=0, sticky="w", pady=5)

        self.months_var = tk.StringVar(value="12")
        ttk.Combobox(
            input_frame,
            textvariable=self.months_var,
            values=["3", "6", "9", "12", "18", "24"],
            width=20,
            state="readonly",
            font=("Segoe UI", 10)
        ).grid(row=2, column=1, pady=5, padx=(10, 0))

        tk.Label(
            input_frame,
            text="Lãi suất (%/tháng):",
            bg="#1a1b2e",
            fg="#a7abc3",
            font=("Segoe UI", 9)
        ).grid(row=3, column=0, sticky="w", pady=5)

        self.rate_var = tk.StringVar(value="1.5")
        tk.Entry(
            input_frame,
            textvariable=self.rate_var,
            width=22,
            bg="#0d0e18",
            fg="white",
            insertbackground="white",
            bd=0,
            font=("Segoe UI", 11)
        ).grid(row=3, column=1, pady=5, padx=(10, 0), ipady=4)

        tk.Button(
            input_frame,
            text="🧮 Tính toán ngay",
            command=self.calculate,
            bg="#8b5cf6",
            fg="white",
            bd=0,
            padx=20,
            pady=8,
            font=("Segoe UI", 10, "bold"),
            cursor="hand2"
        ).grid(row=4, column=0, columnspan=2, pady=(15, 0), sticky="ew")

        res_frame = tk.Frame(calc_frame, bg="#2a2b3d", padx=30, pady=30)
        res_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.lbl_month_pay = tk.Label(
            res_frame,
            text="0đ",
            bg="#2a2b3d",
            fg="#10b981",
            font=("Segoe UI", 28, "bold")
        )
        self.lbl_month_pay.pack(pady=(0, 5))

        tk.Label(
            res_frame,
            text="SỐ TIỀN GÓP MỖI THÁNG",
            bg="#2a2b3d",
            fg="#a7abc3",
            font=("Segoe UI", 10, "bold")
        ).pack(pady=(0, 20))

        detail_frame = tk.Frame(res_frame, bg="#2a2b3d")
        detail_frame.pack(fill=tk.X)

        self.lbl_prepay_amt = tk.Label(
            detail_frame,
            text="Đưa trước: 0đ",
            bg="#2a2b3d",
            fg="#ffffff",
            font=("Segoe UI", 11)
        )
        self.lbl_prepay_amt.pack(anchor="w", pady=4)

        self.lbl_loan_amt = tk.Label(
            detail_frame,
            text="Còn lại: 0đ",
            bg="#2a2b3d",
            fg="#ffffff",
            font=("Segoe UI", 11)
        )
        self.lbl_loan_amt.pack(anchor="w", pady=4)

        self.lbl_total_interest = tk.Label(
            detail_frame,
            text="Tổng tiền lãi: 0đ",
            bg="#2a2b3d",
            fg="#ef4444",
            font=("Segoe UI", 11)
        )
        self.lbl_total_interest.pack(anchor="w", pady=4)

        self.lbl_total_pay = tk.Label(
            detail_frame,
            text="Tổng phải trả: 0đ",
            bg="#2a2b3d",
            fg="#3b82f6",
            font=("Segoe UI", 11, "bold")
        )
        self.lbl_total_pay.pack(anchor="w", pady=4)

        self.price_var.trace_add("write", lambda *_: self.calculate())
        self.prepay_var.trace_add("write", lambda *_: self.calculate())
        self.months_var.trace_add("write", lambda *_: self.calculate())
        self.rate_var.trace_add("write", lambda *_: self.calculate())

        # =========================
        # DANH SÁCH HỒ SƠ TRẢ GÓP
        # =========================
        list_frame = tk.Frame(self.content, bg="#0d0e18")
        list_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 10))

        tool_frame = tk.Frame(list_frame, bg="#0d0e18")
        tool_frame.pack(fill=tk.X, pady=(10, 5))

        tk.Label(
            tool_frame,
            text="📋 Danh sách Hồ sơ Đơn hàng Trả góp",
            bg="#0d0e18",
            fg="#c4b5fd",
            font=("Segoe UI", 12, "bold")
        ).pack(side=tk.LEFT)

        if self.is_admin():
            tk.Button(
                tool_frame,
                text="🧹 Dọn hồ sơ đã xong",
                command=self.delete_completed,
                bg="#ef4444",
                fg="white",
                bd=0,
                padx=15,
                pady=4,
                font=("Segoe UI", 9, "bold"),
                cursor="hand2"
            ).pack(side=tk.RIGHT, padx=(10, 0))

            tk.Button(
                tool_frame,
                text="↩️ Hoàn tác kỳ thu",
                command=self.undo_last_payment,
                bg="#f59e0b",
                fg="white",
                bd=0,
                padx=15,
                pady=4,
                font=("Segoe UI", 9, "bold"),
                cursor="hand2"
            ).pack(side=tk.RIGHT, padx=(10, 0))

            tk.Button(
                tool_frame,
                text="📜 Lịch sử trả góp",
                command=self.show_history,
                bg="#3b82f6",
                fg="white",
                bd=0,
                padx=15,
                pady=4,
                font=("Segoe UI", 9, "bold"),
                cursor="hand2"
            ).pack(side=tk.RIGHT, padx=(10, 0))

        tk.Button(
            tool_frame,
            text="👁️ Xem hồ sơ & thu tiền",
            command=self.show_details,
            bg="#10b981",
            fg="white",
            bd=0,
            padx=15,
            pady=4,
            font=("Segoe UI", 9, "bold"),
            cursor="hand2"
        ).pack(side=tk.RIGHT)

        self.tree = self.create_tree(
            list_frame,
            (
                "ID Đơn",
                "Khách hàng",
                "Sản phẩm",
                "Tổng phải trả",
                "Góp 1 Tháng",
                "Còn nợ",
                "Tiến độ",
                "Đến hạn"
            )
        )

        self.tree.column("ID Đơn", width=60, stretch=tk.NO)
        self.tree.column("Khách hàng", width=160, stretch=tk.YES)
        self.tree.column("Sản phẩm", width=180, stretch=tk.YES)
        self.tree.column("Tổng phải trả", width=120, stretch=tk.NO)
        self.tree.column("Góp 1 Tháng", width=110, stretch=tk.NO)
        self.tree.column("Còn nợ", width=110, stretch=tk.NO)
        self.tree.column("Tiến độ", width=100, stretch=tk.NO, anchor="center")
        self.tree.column("Đến hạn", width=100, stretch=tk.NO, anchor="center")

        self.load_data()

    def money_to_float(self, value):
        try:
            return float(str(value).replace(".", "").replace(",", "").replace("đ", "").strip())
        except:
            return 0

    def get_current_user(self):
        try:
            user_name = getattr(self.winfo_toplevel(), "user_name", "Không rõ")
            user_role = getattr(self.winfo_toplevel(), "user_role", "Không rõ")
            return user_name, user_role
        except:
            return "Không rõ", "Không rõ"

    def log_action(self, action, detail):
        try:
            user_name, user_role = self.get_current_user()
            self.db.add_system_log(user_name, user_role, action, detail)
        except:
            pass

    def is_admin(self):
        try:
            return getattr(self.winfo_toplevel(), "user_role", "") == "Quản trị viên"
        except:
            return False

    def calculate_installment(self, total, prepay_percent, total_months, interest_rate):
        prepay = total * (prepay_percent / 100)
        loan = total - prepay
        total_interest = loan * (interest_rate / 100) * total_months
        monthly_pay = (loan + total_interest) / total_months if total_months > 0 else 0
        total_payable = prepay + loan + total_interest

        return prepay, loan, total_interest, monthly_pay, total_payable

    def calculate(self):
        try:
            price_str = self.price_var.get().replace(",", "").replace(".", "").strip()

            if not price_str:
                self.lbl_month_pay.configure(text="0đ")
                self.lbl_prepay_amt.configure(text="Đưa trước: 0đ")
                self.lbl_loan_amt.configure(text="Còn lại: 0đ")
                self.lbl_total_interest.configure(text="Tổng tiền lãi: 0đ")
                self.lbl_total_pay.configure(text="Tổng phải trả: 0đ")
                return

            price = float(price_str)

            try:
                prepay_percent = float(self.prepay_var.get())
            except:
                prepay_percent = 30

            try:
                months = int(self.months_var.get())
            except:
                months = 12

            try:
                interest_rate = float(self.rate_var.get())
            except:
                interest_rate = 1.5

            prepay, loan, total_interest, monthly_pay, total_payable = self.calculate_installment(
                price,
                prepay_percent,
                months,
                interest_rate
            )

            self.lbl_month_pay.configure(
                text=f"{monthly_pay:,.0f}đ".replace(",", ".")
            )
            self.lbl_prepay_amt.configure(
                text=f"Đưa trước ({prepay_percent}%): {prepay:,.0f}đ".replace(",", ".")
            )
            self.lbl_loan_amt.configure(
                text=f"Còn lại: {loan:,.0f}đ".replace(",", ".")
            )
            self.lbl_total_interest.configure(
                text=f"Tổng tiền lãi ({interest_rate}%/tháng): {total_interest:,.0f}đ".replace(",", ".")
            )
            self.lbl_total_pay.configure(
                text=f"Tổng phải trả: {total_payable:,.0f}đ".replace(",", ".")
            )

        except:
            pass

    def load_data(self):
        for i in self.tree.get_children():
            self.tree.delete(i)

        try:
            orders = self.db.get_orders()
            cur = self.db.conn.cursor()

            for row in orders:
                row_str = " ".join(str(item).lower() for item in row)

                if "trả góp" in row_str or "tra gop" in row_str:
                    try:
                        order_id = row[0]
                        total = float(row[4])
                        created_at = str(row[7])

                        cur.execute("""
                            SELECT total_months, paid_months, prepay_percent, interest_rate
                            FROM installment_tracking
                            WHERE order_id=?
                        """, (order_id,))

                        track = cur.fetchone()

                        if track and track[0] == -1:
                            continue

                        if not track:
                            total_months = 12
                            paid_months = 0
                            prepay_percent = 30
                            interest_rate = 1.5

                            cur.execute("""
                                INSERT OR IGNORE INTO installment_tracking
                                (order_id, total_months, paid_months, prepay_percent, interest_rate)
                                VALUES (?, ?, ?, ?, ?)
                            """, (order_id, total_months, paid_months, prepay_percent, interest_rate))
                            self.db.conn.commit()

                        else:
                            total_months, paid_months, prepay_percent, interest_rate = track
                            interest_rate = float(interest_rate) if interest_rate is not None else 1.5

                        due_date_str = "Chưa rõ"

                        try:
                            base_date = datetime.datetime.strptime(created_at[:10], "%Y-%m-%d")
                            next_date = base_date + datetime.timedelta(days=30 * (paid_months + 1))
                            due_date_str = next_date.strftime("%d/%m/%Y")
                        except:
                            pass

                        prepay, loan, total_interest, monthly_pay, total_payable = self.calculate_installment(
                            total,
                            prepay_percent,
                            total_months,
                            interest_rate
                        )

                        paid_amount = prepay + (monthly_pay * paid_months)
                        debt = total_payable - paid_amount

                        if debt <= 0:
                            debt = 0

                        total_str = f"{total_payable:,.0f}đ".replace(",", ".")
                        monthly_str = f"{monthly_pay:,.0f}đ".replace(",", ".")
                        debt_str = f"{debt:,.0f}đ".replace(",", ".")
                        progress_str = f"{paid_months} / {total_months} tháng"

                        new_r = [
                            order_id,
                            row[1],
                            row[2],
                            total_str,
                            monthly_str,
                            debt_str,
                            progress_str,
                            due_date_str
                        ]

                        self.tree.insert("", tk.END, values=new_r)

                    except:
                        pass

        except:
            pass

    def show_history(self):

        if not self.is_admin():
            messagebox.showwarning(
                "Từ chối",
                "Chỉ Quản trị viên mới được xem lịch sử trả góp!"
            )
            return

        top = tk.Toplevel(self.winfo_toplevel())
        top.title("Lịch sử trả góp & hồ sơ")
        top.geometry("850x550")
        top.configure(bg="#0d0e18")
        top.transient(self.winfo_toplevel())

        notebook = ttk.Notebook(top)
        notebook.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)

        tab1 = tk.Frame(notebook, bg="#1a1b2e")
        tab2 = tk.Frame(notebook, bg="#1a1b2e")
        notebook.add(tab1, text="💵 Nhật ký thu tiền hàng tháng")
        notebook.add(tab2, text="✅ Danh sách Hồ sơ đã xong/xóa")

        tree_logs = self.create_tree(
            tab1,
            ("Mã Đơn", "Khách hàng", "Kỳ thanh toán", "Số tiền thu", "Ngày giờ thu")
        )
        tree_logs.column("Mã Đơn", width=80, stretch=tk.NO)
        tree_logs.column("Khách hàng", width=250, stretch=tk.YES)
        tree_logs.column("Kỳ thanh toán", width=150, stretch=tk.NO)
        tree_logs.column("Số tiền thu", width=150, stretch=tk.NO)
        tree_logs.column("Ngày giờ thu", width=180, stretch=tk.NO)

        try:
            cur = self.db.conn.cursor()
            cur.execute("""
                SELECT order_id, customer_name, month_index, amount, pay_date
                FROM installment_logs
                ORDER BY id DESC
            """)
            for r in cur.fetchall():
                amt = f"{r[3]:,.0f}đ".replace(",", ".")
                tree_logs.insert(
                    "",
                    tk.END,
                    values=(f"#{r[0]}", r[1], f"Tháng thứ {r[2]}", amt, r[4])
                )
        except:
            pass

        tree_comp = self.create_tree(
            tab2,
            ("Mã Đơn", "Khách hàng", "Sản phẩm", "Tổng tiền", "Ngày lập HĐ")
        )
        tree_comp.column("Mã Đơn", width=80, stretch=tk.NO)
        tree_comp.column("Khách hàng", width=200, stretch=tk.YES)
        tree_comp.column("Sản phẩm", width=250, stretch=tk.YES)
        tree_comp.column("Tổng tiền", width=150, stretch=tk.NO)
        tree_comp.column("Ngày lập HĐ", width=150, stretch=tk.NO)

        try:
            orders = self.db.get_orders()
            cur = self.db.conn.cursor()

            for row in orders:
                oid = row[0]
                cur.execute(
                    "SELECT total_months FROM installment_tracking WHERE order_id=?",
                    (oid,)
                )
                track = cur.fetchone()

                if track and track[0] == -1:
                    total_str = f"{float(row[4]):,.0f}đ".replace(",", ".")
                    tree_comp.insert(
                        "",
                        tk.END,
                        values=(f"#{oid}", row[1], row[2], total_str, row[7])
                    )
        except:
            pass

    def delete_completed(self):

        if not self.is_admin():
            messagebox.showwarning(
                "Từ chối",
                "Chỉ Quản trị viên mới được xóa hồ sơ trả góp!"
            )
            return

        selected = self.tree.selection()

        if not selected:
            messagebox.showwarning(
                "Chú ý",
                "Vui lòng click chọn một khách hàng trong danh sách trước khi xóa!"
            )
            return

        values = self.tree.item(selected[0], "values")
        order_id = values[0]

        cur = self.db.conn.cursor()
        cur.execute("""
            SELECT total_months, paid_months
            FROM installment_tracking
            WHERE order_id=?
        """, (order_id,))

        track = cur.fetchone()

        if not track:
            self.db.conn.execute("""
                INSERT INTO installment_tracking
                (order_id, total_months, paid_months, prepay_percent, interest_rate)
                VALUES (?, ?, ?, ?, ?)
            """, (order_id, 12, 12, 30, 1.5))
            self.db.conn.commit()
            track = (12, 12)

        if track and track[1] >= track[0]:
            if messagebox.askyesno(
                "Xác nhận",
                f"Bạn có chắc chắn muốn dọn dẹp hồ sơ của {values[1]} không?\n\n"
                f"Hồ sơ sẽ được chuyển vào mục Lịch sử, báo cáo Doanh thu vẫn giữ nguyên."
            ):
                self.db.conn.execute(
                    "UPDATE installment_tracking SET total_months = -1 WHERE order_id=?",
                    (order_id,)
                )
                self.db.conn.commit()
                self.load_data()
                messagebox.showinfo("Thành công", "Đã dọn dẹp hồ sơ hoàn tất!")
        else:
            messagebox.showwarning(
                "Từ chối",
                f"Khách hàng {values[1]} CHƯA thanh toán xong!\n"
                f"Không thể xóa hồ sơ khi vẫn còn nợ."
            )

    def undo_last_payment(self):
        if not self.is_admin():
            messagebox.showwarning(
                "Từ chối",
                "Chỉ Quản trị viên mới được hoàn tác kỳ thu trả góp!"
            )
            return

        selected = self.tree.selection()

        if not selected:
            messagebox.showwarning(
                "Chú ý",
                "Vui lòng chọn một hồ sơ trả góp cần hoàn tác!"
            )
            return

        values = self.tree.item(selected[0], "values")
        order_id = values[0]
        customer_name = values[1]
        product_name = values[2]

        try:
            cur = self.db.conn.cursor()

            cur.execute("""
                SELECT total_months, paid_months
                FROM installment_tracking
                WHERE order_id=?
            """, (order_id,))

            track = cur.fetchone()

            if not track:
                messagebox.showerror("Lỗi", "Không tìm thấy hồ sơ trả góp!")
                return

            total_months, paid_months = track

            if paid_months <= 0:
                messagebox.showinfo(
                    "Thông báo",
                    "Hồ sơ này chưa thu kỳ nào nên không thể hoàn tác."
                )
                return

            cur.execute("""
                SELECT id, month_index, amount, pay_date
                FROM installment_logs
                WHERE order_id=?
                ORDER BY id DESC
                LIMIT 1
            """, (order_id,))

            last_log = cur.fetchone()

            if not last_log:
                messagebox.showwarning(
                    "Chú ý",
                    "Không tìm thấy lịch sử thu tiền gần nhất để hoàn tác."
                )
                return

            log_id, month_index, amount, pay_date = last_log
            amount_text = f"{float(amount):,.0f}đ".replace(",", ".")

            if not messagebox.askyesno(
                "Xác nhận hoàn tác",
                f"Bạn có chắc chắn muốn hoàn tác kỳ thu gần nhất không?\n\n"
                f"Đơn hàng: #{order_id}\n"
                f"Khách hàng: {customer_name}\n"
                f"Sản phẩm: {product_name}\n"
                f"Kỳ thu: Tháng thứ {month_index}\n"
                f"Số tiền: {amount_text}\n"
                f"Ngày thu: {pay_date}\n\n"
                f"Tiến độ sẽ giảm từ {paid_months}/{total_months} xuống {paid_months - 1}/{total_months}."
            ):
                return

            cur.execute("""
                UPDATE installment_tracking
                SET paid_months = paid_months - 1
                WHERE order_id=? AND paid_months > 0
            """, (order_id,))

            cur.execute("""
                DELETE FROM installment_logs
                WHERE id=?
            """, (log_id,))

            self.db.conn.commit()

            amount_text = f"{float(amount):,.0f}đ".replace(",", ".")


            self.log_action(
                "Hoàn tác trả góp",
                f"Đã hoàn tác kỳ thu trả góp đơn #{order_id}: Khách hàng {customer_name}; Sản phẩm {product_name}; Kỳ thu tháng {month_index}; Số tiền {amount_text}; Tiến độ {paid_months}/{total_months} → {paid_months - 1}/{total_months}"
            )

            self.load_data()

            messagebox.showinfo(
                "Thành công",
                f"Đã hoàn tác kỳ thu tháng thứ {month_index} của đơn #{order_id}!"
            )

        except Exception as e:
            messagebox.showerror(
                "Lỗi",
                f"Không thể hoàn tác kỳ thu.\nChi tiết: {e}"
            )

    def show_details(self):
        selected = self.tree.selection()

        if not selected:
            messagebox.showwarning(
                "Chú ý",
                "Vui lòng click chọn một khách hàng trong danh sách để xem hồ sơ!"
            )
            return

        try:
            values = self.tree.item(selected[0], "values")
            order_id = values[0]

            cur = self.db.conn.cursor()
            cur.execute("""
                SELECT total_months, paid_months, prepay_percent, interest_rate
                FROM installment_tracking
                WHERE order_id=?
            """, (order_id,))

            track = cur.fetchone()

            if not track:
                total_months, paid_months, prepay_percent, interest_rate = 12, 0, 30, 1.5

                self.db.conn.execute("""
                    INSERT INTO installment_tracking
                    (order_id, total_months, paid_months, prepay_percent, interest_rate)
                    VALUES (?, ?, ?, ?, ?)
                """, (order_id, 12, 0, 30, 1.5))

                self.db.conn.commit()
            else:
                total_months, paid_months, prepay_percent, interest_rate = track
                interest_rate = float(interest_rate) if interest_rate is not None else 1.5

            top = tk.Toplevel(self.winfo_toplevel())
            top.title(f"Hồ sơ trả góp: {values[1]}")
            top.geometry("480x680")
            top.configure(bg="#0d0e18")
            top.transient(self.winfo_toplevel())
            top.grab_set()

            tk.Label(
                top,
                text="HỒ SƠ KHÁCH HÀNG",
                fg="#7c3aed",
                bg="#0d0e18",
                font=("Segoe UI", 16, "bold")
            ).pack(pady=(25, 15))

            info_frame = tk.Frame(
                top,
                bg="#1a1b2e",
                padx=20,
                pady=20,
                highlightbackground="#2a2b3d",
                highlightthickness=1
            )
            info_frame.pack(fill=tk.X, padx=30)

            def add_info(label, value, color="#ffffff", bold=False):
                f = tk.Frame(info_frame, bg="#1a1b2e")
                f.pack(fill=tk.X, pady=6)

                tk.Label(
                    f,
                    text=label,
                    fg="#a7abc3",
                    bg="#1a1b2e",
                    font=("Segoe UI", 10)
                ).pack(side=tk.LEFT)

                font_st = ("Segoe UI", 11, "bold") if bold else ("Segoe UI", 11)

                tk.Label(
                    f,
                    text=value,
                    fg=color,
                    bg="#1a1b2e",
                    font=font_st
                ).pack(side=tk.RIGHT)

            add_info("Mã đơn hàng:", f"#{order_id}")
            add_info("Tên khách hàng:", values[1])
            add_info("Sản phẩm mua:", values[2])
            add_info(
                "Tiến độ thanh toán:",
                f"{paid_months} / {total_months} tháng",
                color="#f59e0b",
                bold=True
            )

            tk.Frame(info_frame, height=1, bg="#2a2b3d").pack(fill=tk.X, pady=10)

            debt_from_table = self.money_to_float(values[5])

            cur.execute("SELECT total FROM orders WHERE id=?", (order_id,))
            order_total_row = cur.fetchone()
            order_total = float(order_total_row[0]) if order_total_row else 0

            prepay, loan, total_interest, monthly_pay, total_payable = self.calculate_installment(
                order_total,
                prepay_percent,
                total_months,
                interest_rate
            )

            add_info("Tổng giá sản phẩm:", f"{order_total:,.0f}đ".replace(",", "."), bold=True)
            add_info(f"Đưa trước ({prepay_percent}%):", f"{prepay:,.0f}đ".replace(",", "."), bold=True)
            add_info("Còn lại:", f"{loan:,.0f}đ".replace(",", "."), bold=True)
            add_info(
                f"Lãi ({interest_rate}%/tháng):",
                f"{total_interest:,.0f}đ".replace(",", "."),
                color="#ef4444",
                bold=True
            )
            add_info(
                "Góp mỗi tháng:",
                f"{monthly_pay:,.0f}đ".replace(",", "."),
                color="#3b82f6",
                bold=True
            )
            add_info(
                "Tổng phải trả:",
                f"{total_payable:,.0f}đ".replace(",", "."),
                color="#10b981",
                bold=True
            )

            tk.Frame(info_frame, height=1, bg="#2a2b3d").pack(fill=tk.X, pady=10)

            add_info(
                "Công nợ hiện tại:",
                f"{debt_from_table:,.0f}đ".replace(",", "."),
                color="#ef4444",
                bold=True
            )

            def collect_money():
                if paid_months >= total_months:
                    messagebox.showinfo(
                        "Hoàn tất",
                        f"🎉 Khách hàng {values[1]} đã hoàn thành trả góp.\n"
                        f"Hãy bấm nút 'Xóa hồ sơ' ở ngoài danh sách để dọn dẹp.",
                        parent=top
                    )
                    return

                try:
                    self.db.conn.execute(
                        "UPDATE installment_tracking SET paid_months = paid_months + 1 WHERE order_id=?",
                        (order_id,)
                    )

                    self.db.conn.execute("""
                        INSERT INTO installment_logs
                        (order_id, customer_name, month_index, amount, pay_date)
                        VALUES (?, ?, ?, ?, datetime('now', 'localtime'))
                    """, (order_id, values[1], paid_months + 1, monthly_pay))

                    self.db.conn.commit()

                    amount_text = f"{monthly_pay:,.0f}đ".replace(",", ".")

                    self.log_action(
                        "Thu tiền trả góp",
                        f"Đã thu tiền trả góp đơn #{order_id}: Khách hàng {values[1]}; "
                        f"Sản phẩm {values[2]}; Kỳ thu tháng {paid_months + 1}; "
                        f"Số tiền {amount_text}; Tiến độ {paid_months}/{total_months} → {paid_months + 1}/{total_months}"
                    )

                    messagebox.showinfo(
                        "Thành công",
                        f"✅ Đã thu tiền thành công tháng thứ {paid_months + 1} "
                        f"của khách hàng {values[1]}.\n"
                        f"Công nợ đã được trừ tự động vào hệ thống!",
                        parent=top
                    )

                    self.load_data()
                    top.destroy()

                except Exception as e:
                    messagebox.showerror(
                        "Lỗi",
                        f"Không thể lưu dữ liệu: {e}",
                        parent=top
                    )

            btn_text = (
                "💵 XÁC NHẬN THU TIỀN KỲ NÀY"
                if paid_months < total_months
                else "HOÀN THÀNH TRẢ GÓP"
            )

            btn_color = "#10b981" if paid_months < total_months else "#6f7288"

            tk.Button(
                top,
                text=btn_text,
                command=collect_money,
                bg=btn_color,
                fg="white",
                font=("Segoe UI", 11, "bold"),
                pady=12,
                bd=0,
                cursor="hand2"
            ).pack(fill=tk.X, padx=30, pady=(30, 0))

        except Exception as e:
            messagebox.showerror("Lỗi", f"Không thể mở hồ sơ!\nChi tiết: {e}")
# ============================================================================
# CÁC TAB KHÁC
# ============================================================================
class PaymentsView(BaseView):
    def __init__(self, parent, db, ai=None):
        super().__init__(parent, db, "💰 Thanh toán", "Theo dõi giao dịch tiền mặt, chuyển khoản, thẻ và ví điện tử", ai)
        tree = self.create_tree(self.content, ("ID", "Mã đơn", "Khách hàng", "Số tiền", "Phương thức", "Ngày thanh toán"))
        tree.column("ID", width=60, stretch=tk.NO)
        tree.column("Mã đơn", width=120, stretch=tk.NO)
        tree.column("Khách hàng", width=300, stretch=tk.YES)
        tree.column("Số tiền", width=150, stretch=tk.NO)
        tree.column("Phương thức", width=150, stretch=tk.NO)
        tree.column("Ngày thanh toán", width=180, stretch=tk.YES)
        for row in self.db.get_payments():
            r = list(row)
            r[3] = f"{r[3]:,.0f}".replace(",", ".") + "đ" 
            tree.insert("", tk.END, values=r)

class ReportsView(BaseView):
    def __init__(self, parent, db, ai=None):
        super().__init__(
            parent,
            db,
            "📈 Dashboard Báo Cáo",
            "Tổng hợp doanh thu và biểu đồ phân tích sản phẩm",
            ai
        )

        self.summary = self.db.analytics_summary()
        self.best_sellers = self.db.best_sellers()

        # =========================
        # THANH CÔNG CỤ BÁO CÁO
        # =========================
        tool_frame = tk.Frame(self.content, bg=COLORS["bg"])
        tool_frame.pack(fill=tk.X, pady=(0, 10))

        tk.Button(
            tool_frame,
            text="📤 Xuất Excel",
            command=self.export_excel,
            bg="#10b981",
            fg="white",
            bd=0,
            padx=18,
            pady=8,
            font=("Segoe UI", 10, "bold"),
            cursor="hand2"
        ).pack(side=tk.RIGHT, padx=5)

        tk.Button(
            tool_frame,
            text="🔄 Làm mới",
            command=self.refresh_report,
            bg="#3b82f6",
            fg="white",
            bd=0,
            padx=18,
            pady=8,
            font=("Segoe UI", 10, "bold"),
            cursor="hand2"
        ).pack(side=tk.RIGHT, padx=5)

        # =========================
        # THẺ THỐNG KÊ
        # =========================
        cards_frame = tk.Frame(self.content, bg=COLORS["bg"])
        cards_frame.pack(fill=tk.X, pady=(0, 15))

        def create_card(parent, title, value, color):
            card = tk.Frame(parent, bg="#1a1b2e", padx=20, pady=20)
            card.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)

            tk.Label(
                card,
                text=title,
                fg="#a7abc3",
                bg="#1a1b2e",
                font=("Segoe UI", 10, "bold")
            ).pack(anchor="w")

            tk.Label(
                card,
                text=value,
                fg=color,
                bg="#1a1b2e",
                font=("Segoe UI", 20, "bold")
            ).pack(anchor="w", pady=(5, 0))

        create_card(
            cards_frame,
            "💰 TỔNG DOANH THU",
            f"{self.summary['revenue']:,.0f}đ".replace(",", "."),
            "#10b981"
        )

        create_card(
            cards_frame,
            "📦 TỔNG ĐƠN HÀNG",
            str(self.summary["orders"]),
            "#3b82f6"
        )

        create_card(
            cards_frame,
            "📱 TỔNG THIẾT BỊ",
            str(self.summary["total_devices"]),
            "#8b5cf6"
        )

        create_card(
            cards_frame,
            "⚠️ TỒN KHO THẤP",
            str(self.summary["low_stock"]),
            "#ef4444"
        )

        # =========================
        # BIỂU ĐỒ BÁN CHẠY
        # =========================
        chart_frame = tk.Frame(self.content, bg="#1a1b2e", padx=20, pady=20)
        chart_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        tk.Label(
            chart_frame,
            text="📊 TOP 5 SẢN PHẨM BÁN CHẠY NHẤT",
            fg="#ffffff",
            bg="#1a1b2e",
            font=("Segoe UI", 12, "bold")
        ).pack(pady=(0, 5))

        if self.best_sellers:
            names = [
                item[0][:20] + "..." if len(item[0]) > 20 else item[0]
                for item in self.best_sellers
            ]
            sold = [item[1] for item in self.best_sellers]

            plt.style.use("dark_background")
            fig, ax = plt.subplots(figsize=(8, 4), dpi=100)
            fig.patch.set_facecolor("#1a1b2e")
            ax.set_facecolor("#1a1b2e")

            bars = ax.bar(names, sold, color="#7c3aed", width=0.4)

            ax.set_xticks(range(len(names)))
            ax.set_xticklabels(names, rotation=15, ha="right")

            for bar in bars:
                yval = bar.get_height()
                ax.text(
                    bar.get_x() + bar.get_width() / 2,
                    yval + 0.05,
                    int(yval),
                    ha="center",
                    va="bottom",
                    color="white",
                    fontweight="bold",
                    fontsize=10
                )

            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)
            ax.spines["left"].set_color("#575a70")
            ax.spines["bottom"].set_color("#575a70")
            ax.tick_params(axis="x", colors="#a7abc3", labelsize=10)
            ax.tick_params(axis="y", colors="#a7abc3", labelsize=10)

            plt.tight_layout()
            fig.subplots_adjust(bottom=0.25)

            canvas = FigureCanvasTkAgg(fig, master=chart_frame)
            canvas.draw()
            canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        else:
            tk.Label(
                chart_frame,
                text="Chưa có dữ liệu bán hàng để vẽ biểu đồ.",
                fg="#a7abc3",
                bg="#1a1b2e",
                font=("Segoe UI", 11)
            ).pack(expand=True)

    def refresh_report(self):
        self.destroy()
        ReportsView(self.master, self.db)

    def export_excel(self):
        try:
            file_path = filedialog.asksaveasfilename(
                title="Lưu báo cáo doanh thu",
                defaultextension=".xlsx",
                filetypes=[("Excel files", "*.xlsx")]
            )

            if not file_path:
                return

            wb = Workbook()

            # =========================
            # SHEET 1: TỔNG QUAN
            # =========================
            ws = wb.active
            ws.title = "Tong quan"

            title_fill = PatternFill("solid", fgColor="7C3AED")
            header_fill = PatternFill("solid", fgColor="1F2937")
            green_fill = PatternFill("solid", fgColor="10B981")
            white_font = Font(color="FFFFFF", bold=True)
            title_font = Font(color="FFFFFF", bold=True, size=16)
            bold_font = Font(bold=True)
            border = Border(
                left=Side(style="thin"),
                right=Side(style="thin"),
                top=Side(style="thin"),
                bottom=Side(style="thin")
            )

            ws.merge_cells("A1:D1")
            ws["A1"] = "BÁO CÁO DOANH THU MOBILEVIET"
            ws["A1"].fill = title_fill
            ws["A1"].font = title_font
            ws["A1"].alignment = Alignment(horizontal="center")

            ws["A3"] = "Chỉ tiêu"
            ws["B3"] = "Giá trị"

            for cell in ws[3]:
                cell.fill = header_fill
                cell.font = white_font
                cell.alignment = Alignment(horizontal="center")
                cell.border = border

            summary_rows = [
                ("Tổng doanh thu", self.summary["revenue"]),
                ("Tổng đơn hàng", self.summary["orders"]),
                ("Tổng thiết bị", self.summary["total_devices"]),
                ("Thiết bị tồn kho thấp", self.summary["low_stock"]),
            ]

            row_index = 4
            for label, value in summary_rows:
                ws.cell(row=row_index, column=1, value=label)
                ws.cell(row=row_index, column=2, value=value)

                ws.cell(row=row_index, column=1).border = border
                ws.cell(row=row_index, column=2).border = border

                if label == "Tổng doanh thu":
                    ws.cell(row=row_index, column=2).number_format = '#,##0"đ"'
                    ws.cell(row=row_index, column=2).fill = green_fill
                    ws.cell(row=row_index, column=2).font = white_font

                row_index += 1

            ws.column_dimensions["A"].width = 30
            ws.column_dimensions["B"].width = 25

            # =========================
            # SHEET 2: ĐƠN HÀNG
            # =========================
            ws2 = wb.create_sheet("Don hang")

            headers = [
                "ID",
                "Khách hàng",
                "Thiết bị",
                "Số lượng",
                "Tổng tiền",
                "Thanh toán",
                "Trạng thái",
                "Ngày lập"
            ]

            ws2.append(headers)

            for cell in ws2[1]:
                cell.fill = header_fill
                cell.font = white_font
                cell.alignment = Alignment(horizontal="center")
                cell.border = border

            orders = self.db.get_orders()

            for order in orders:
                ws2.append(list(order))

            for row in ws2.iter_rows(min_row=2):
                for cell in row:
                    cell.border = border

                # Cột tổng tiền
                row[4].number_format = '#,##0"đ"'

            ws2.column_dimensions["A"].width = 8
            ws2.column_dimensions["B"].width = 25
            ws2.column_dimensions["C"].width = 35
            ws2.column_dimensions["D"].width = 12
            ws2.column_dimensions["E"].width = 18
            ws2.column_dimensions["F"].width = 18
            ws2.column_dimensions["G"].width = 18
            ws2.column_dimensions["H"].width = 22

            # =========================
            # SHEET 3: SẢN PHẨM BÁN CHẠY
            # =========================
            ws3 = wb.create_sheet("San pham ban chay")
            ws3.append(["Tên sản phẩm", "Số lượng đã bán"])

            for cell in ws3[1]:
                cell.fill = header_fill
                cell.font = white_font
                cell.alignment = Alignment(horizontal="center")
                cell.border = border

            for name, sold in self.best_sellers:
                ws3.append([name, sold])

            for row in ws3.iter_rows(min_row=2):
                for cell in row:
                    cell.border = border

            ws3.column_dimensions["A"].width = 40
            ws3.column_dimensions["B"].width = 20

            # =========================
            # SHEET 4: TỒN KHO THẤP
            # =========================
            ws4 = wb.create_sheet("Ton kho thap")
            ws4.append(["Tên thiết bị", "Số lượng tồn"])

            for cell in ws4[1]:
                cell.fill = header_fill
                cell.font = white_font
                cell.alignment = Alignment(horizontal="center")
                cell.border = border

            for name, stock in self.db.low_stock_devices():
                ws4.append([name, stock])

            for row in ws4.iter_rows(min_row=2):
                for cell in row:
                    cell.border = border

            ws4.column_dimensions["A"].width = 40
            ws4.column_dimensions["B"].width = 18

            wb.save(file_path)

            messagebox.showinfo(
                "Thành công",
                f"Đã xuất báo cáo Excel thành công!\n\n{file_path}"
            )

        except Exception as e:
            messagebox.showerror(
                "Lỗi",
                f"Không thể xuất Excel.\nChi tiết: {e}"
            )

class EmployeeReportsView(BaseView):
    def __init__(self, parent, db, ai=None):
        super().__init__(
            parent,
            db,
            "👥 Báo cáo nhân viên",
            "Tình hình nhân sự và chi phí lương",
            ai
        )

        self.tree = self.create_tree(
            self.content,
            ("STT", "Họ tên", "Chức vụ", "SĐT", "Lương", "Trạng thái")
        )

        self.tree.column("STT", width=60, stretch=tk.NO, anchor="center")
        self.tree.column("Họ tên", width=300, stretch=tk.YES)
        self.tree.column("Chức vụ", width=150, stretch=tk.NO, anchor="center")
        self.tree.column("SĐT", width=150, stretch=tk.NO, anchor="center")
        self.tree.column("Lương", width=150, stretch=tk.NO, anchor="center")
        self.tree.column("Trạng thái", width=150, stretch=tk.YES, anchor="center")

        self.load_data()

    def load_data(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        for index, row in enumerate(self.db.get_employee_report(), start=1):
            _, name, role, phone, salary, status = row
            salary_text = self.format_money(salary)

            self.tree.insert(
                "",
                tk.END,
                values=(index, name, role, phone, salary_text, status)
            )

    def format_money(self, value):
        try:
            return f"{float(value):,.0f}đ".replace(",", ".")
        except Exception:
            return str(value)


class AccountsView(BaseView):
    def __init__(self, parent, db, ai=None):
        super().__init__(
            parent,
            db,
            "🔑 Quản lý tài khoản",
            "Danh sách phân quyền tài khoản đăng nhập hệ thống",
            ai
        )

        # Map STT hiển thị -> ID thật trong database
        self.account_id_map = {}

        self.search_var, _ = self.create_toolbar(
            self.content,
            add_cmd=self.add_item,
            edit_cmd=self.edit_item,
            delete_cmd=self.delete_item,
            refresh_cmd=self.load_data
        )

        self.tree = self.create_tree(
            self.content,
            ("STT", "Tên đăng nhập", "Họ và tên", "Quyền hạn")
        )

        self.tree.column("STT", width=80, minwidth=80, stretch=False, anchor="center")
        self.tree.column("Tên đăng nhập", width=250, minwidth=250, stretch=False)
        self.tree.column("Họ và tên", width=300, minwidth=300, stretch=True)
        self.tree.column("Quyền hạn", width=200, minwidth=200, stretch=False, anchor="center")

        self.search_var.trace_add("write", lambda *_: self.load_data(self.search_var.get()))
        self.load_data()

    def get_current_user(self):
        try:
            user_name = getattr(self.winfo_toplevel(), "user_name", "Không rõ")
            user_role = getattr(self.winfo_toplevel(), "user_role", "Không rõ")
            return user_name, user_role
        except:
            return "Không rõ", "Không rõ"

    def log_action(self, action, detail):
        try:
            user_name, user_role = self.get_current_user()

            self.db.add_system_log(
                user_name,
                user_role,
                action,
                detail
            )
        except:
            pass

    def get_selected_account_id(self):
        selected = self.tree.selection()

        if not selected:
            return None

        values = self.tree.item(selected[0], "values")

        if not values:
            return None

        stt = str(values[0])
        return self.account_id_map.get(stt)

    def load_data(self, keyword=""):
        for i in self.tree.get_children():
            self.tree.delete(i)

        self.account_id_map.clear()

        try:
            keyword_search = f"%{keyword}%"
            cur = self.db.conn.cursor()

            cur.execute("""
                SELECT id, username, full_name, role
                FROM accounts
                WHERE username LIKE ? OR full_name LIKE ?
                ORDER BY id ASC
            """, (keyword_search, keyword_search))

            rows = cur.fetchall()

            for index, row in enumerate(rows, start=1):
                real_id, username, full_name, role = row
                stt = str(index)

                self.account_id_map[stt] = real_id

                self.tree.insert(
                    "",
                    tk.END,
                    values=(
                        stt,
                        username,
                        full_name,
                        role
                    )
                )

        except Exception as e:
            print("Lỗi tải danh sách tài khoản:", e)

    def add_item(self):
        self.show_account_form()

    def edit_item(self):
        account_id = self.get_selected_account_id()

        if account_id:
            self.show_account_form(account_id)
        else:
            messagebox.showwarning("Chú ý", "Vui lòng chọn tài khoản cần sửa!")

    def delete_item(self):
        account_id = self.get_selected_account_id()

        if not account_id:
            messagebox.showwarning("Chú ý", "Vui lòng chọn tài khoản cần xóa!")
            return

        if str(account_id) == "1":
            messagebox.showwarning(
                "Cảnh báo",
                "Không được phép xoá tài khoản Admin gốc của hệ thống!"
            )
            return

        account = self.db.get_account_by_id(account_id)

        if not account:
            messagebox.showerror("Lỗi", "Không tìm thấy tài khoản cần xóa!")
            return

        account_id, username, full_name, role = account

        if messagebox.askyesno(
            "Xác nhận",
            f"Bạn có chắc chắn muốn xóa tài khoản này không?\n\n"
            f"Tên đăng nhập: {username}\n"
            f"Họ tên: {full_name}\n"
            f"Quyền: {role}"
        ):
            try:
                self.db.conn.execute("DELETE FROM accounts WHERE id=?", (account_id,))
                self.db.conn.commit()

                self.log_action(
                    "Xóa tài khoản",
                    f"Đã xóa tài khoản {username}: Họ tên {full_name}; Quyền {role}"
                )

                self.load_data()
                messagebox.showinfo("Thành công", "Đã xóa tài khoản thành công!")

            except Exception as e:
                messagebox.showerror("Lỗi", f"Không thể xóa tài khoản: {e}")

    def show_account_form(self, account_id=None):
        form = tk.Toplevel(self.winfo_toplevel())
        form.title("Cập nhật Tài khoản" if account_id else "Thêm Tài khoản mới")
        form.geometry("460x470")
        form.configure(bg="#0d0e18")
        form.transient(self.winfo_toplevel())
        form.grab_set()

        content = tk.Frame(form, bg="#0d0e18", padx=30, pady=20)
        content.pack(fill=tk.BOTH, expand=True)

        tk.Label(
            content,
            text="THÔNG TIN TÀI KHOẢN",
            fg="#7c3aed",
            bg="#0d0e18",
            font=("Segoe UI", 14, "bold")
        ).pack(pady=(0, 20))

        user_var = tk.StringVar()
        pass_var = tk.StringVar()
        name_var = tk.StringVar()
        role_var = tk.StringVar(value="Nhân viên")

        if account_id:
            old_account = self.db.get_account_by_id(account_id)

            if old_account:
                _, username, full_name, role = old_account
                user_var.set(username)
                name_var.set(full_name)
                role_var.set(role)

        def create_input(label_text, var, show=None):
            tk.Label(
                content,
                text=label_text,
                fg="#a7abc3",
                bg="#0d0e18",
                font=("Segoe UI", 10)
            ).pack(anchor="w")

            entry = tk.Entry(
                content,
                textvariable=var,
                show=show,
                bg="#1a1b2e",
                fg="#ffffff",
                insertbackground="#ffffff",
                relief=tk.FLAT,
                font=("Segoe UI", 11)
            )
            entry.pack(fill=tk.X, pady=(5, 15), ipady=5)
            return entry

        username_entry = create_input("Tên đăng nhập (Username)", user_var)

        if account_id:
            password_entry = create_input("Mật khẩu mới (để trống nếu không đổi)", pass_var, show="*")
        else:
            password_entry = create_input("Mật khẩu", pass_var, show="*")

        name_entry = create_input("Họ và tên người dùng", name_var)

        tk.Label(
            content,
            text="Quyền hạn",
            fg="#a7abc3",
            bg="#0d0e18",
            font=("Segoe UI", 10)
        ).pack(anchor="w")

        role_cb = ttk.Combobox(
            content,
            textvariable=role_var,
            values=["Quản trị viên", "Nhân viên"],
            state="readonly",
            font=("Segoe UI", 11)
        )
        role_cb.pack(fill=tk.X, pady=(5, 20), ipady=5)

        def save_account():
            username = user_var.get().strip()
            password = pass_var.get().strip()
            full_name = name_var.get().strip()
            role = role_var.get().strip()

            if not username:
                messagebox.showerror("Lỗi", "Vui lòng nhập tên đăng nhập!", parent=form)
                return

            if len(username) < 3:
                messagebox.showerror("Lỗi", "Tên đăng nhập phải có ít nhất 3 ký tự!", parent=form)
                return

            if not account_id and not password:
                messagebox.showerror("Lỗi", "Vui lòng nhập mật khẩu!", parent=form)
                return

            if password and len(password) < 6:
                messagebox.showerror("Lỗi", "Mật khẩu phải có ít nhất 6 ký tự!", parent=form)
                return

            if not full_name:
                messagebox.showerror("Lỗi", "Vui lòng nhập họ và tên!", parent=form)
                return

            if role not in ["Quản trị viên", "Nhân viên"]:
                messagebox.showerror("Lỗi", "Quyền hạn không hợp lệ!", parent=form)
                return

            try:
                if account_id:
                    if str(account_id) == "1" and role != "Quản trị viên":
                        messagebox.showwarning(
                            "Cảnh báo",
                            "Không được hạ quyền tài khoản Admin gốc!",
                            parent=form
                        )
                        return

                    old = self.db.get_account_by_id(account_id)

                    old_username = old[1] if old else ""
                    old_full_name = old[2] if old else ""
                    old_role = old[3] if old else ""

                    self.db.update_account(
                        account_id,
                        username,
                        password,
                        full_name,
                        role
                    )

                    changes = []

                    if old_username != username:
                        changes.append(f"Tên đăng nhập: {old_username} → {username}")

                    if old_full_name != full_name:
                        changes.append(f"Họ tên: {old_full_name} → {full_name}")

                    if old_role != role:
                        changes.append(f"Quyền: {old_role} → {role}")

                    if password:
                        changes.append("Mật khẩu: Đã thay đổi")

                    if changes:
                        detail = f"Đã sửa tài khoản {old_username}: " + "; ".join(changes)
                    else:
                        detail = f"Đã mở form sửa tài khoản {username} nhưng không thay đổi dữ liệu"

                    self.log_action("Sửa tài khoản", detail)

                else:
                    self.db.create_account(
                        username,
                        password,
                        full_name,
                        role
                    )

                    self.log_action(
                        "Thêm tài khoản",
                        f"Đã thêm tài khoản mới {username}: Họ tên {full_name}; Quyền {role}"
                    )

                self.load_data()
                form.destroy()
                messagebox.showinfo("Thành công", "Lưu thông tin tài khoản thành công!")

            except Exception as e:
                messagebox.showerror(
                    "Lỗi",
                    f"Tên đăng nhập đã tồn tại hoặc có lỗi xảy ra!\nChi tiết: {e}",
                    parent=form
                )

        def enter_save(event=None):
            save_account()
            return "break"

        form.bind("<Return>", enter_save)
        form.bind("<KP_Enter>", enter_save)

        username_entry.bind("<Return>", enter_save)
        password_entry.bind("<Return>", enter_save)
        name_entry.bind("<Return>", enter_save)
        role_cb.bind("<Return>", enter_save)
        role_cb.bind("<KP_Enter>", enter_save)

        tk.Button(
            content,
            text="💾 LƯU TÀI KHOẢN",
            command=save_account,
            bg="#7c3aed",
            fg="#ffffff",
            activebackground="#6d28d9",
            activeforeground="#ffffff",
            relief=tk.FLAT,
            font=("Segoe UI", 10, "bold"),
            cursor="hand2"
        ).pack(fill=tk.X, ipady=8)

        username_entry.focus_set()

class BackupView(BaseView):
    def __init__(self, parent, db, ai=None):
        super().__init__(
            parent,
            db,
            "💾 Sao lưu dữ liệu",
            "Sao lưu và khôi phục database MobileViet để tránh mất dữ liệu",
            ai
        )

        self.db_file = "mobile_store.db"
        self.backup_dir = "backups"

        os.makedirs(self.backup_dir, exist_ok=True)

        container = tk.Frame(self.content, bg="#0d0e18")
        container.pack(fill=tk.BOTH, expand=True, padx=25, pady=20)

        title_card = tk.Frame(
            container,
            bg="#1a1b2e",
            padx=25,
            pady=22,
            highlightbackground="#2a2b3d",
            highlightthickness=1
        )
        title_card.pack(fill=tk.X, pady=(0, 18))

        tk.Label(
            title_card,
            text="💾 QUẢN LÝ SAO LƯU DATABASE",
            bg="#1a1b2e",
            fg="#c4b5fd",
            font=("Segoe UI", 16, "bold")
        ).pack(anchor="w")

        tk.Label(
            title_card,
            text=(
                "Sao lưu giúp bạn giữ lại dữ liệu cũ. Khi database bị lỗi hoặc mất dữ liệu, "
                "bạn có thể khôi phục từ file backup đã lưu."
            ),
            bg="#1a1b2e",
            fg="#a7abc3",
            font=("Segoe UI", 10),
            wraplength=900,
            justify="left"
        ).pack(anchor="w", pady=(8, 0))

        btn_frame = tk.Frame(container, bg="#0d0e18")
        btn_frame.pack(fill=tk.X, pady=(0, 18))

        self.create_action_card(
            btn_frame,
            "📤 Sao lưu database",
            "Tạo một bản copy của mobile_store.db vào thư mục backups.",
            "#10b981",
            self.backup_database
        ).pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 8))

        self.create_action_card(
            btn_frame,
            "📥 Khôi phục database",
            "Chọn file .db đã sao lưu để khôi phục dữ liệu cũ.",
            "#3b82f6",
            self.restore_database
        ).pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=8)

        self.create_action_card(
            btn_frame,
            "📂 Mở thư mục backup",
            "Mở thư mục chứa các file sao lưu database.",
            "#8b5cf6",
            self.open_backup_folder
        ).pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(8, 0))

        info_frame = tk.Frame(
            container,
            bg="#111322",
            padx=20,
            pady=18,
            highlightbackground="#2a2b3d",
            highlightthickness=1
        )
        info_frame.pack(fill=tk.X)

        self.info_label = tk.Label(
            info_frame,
            text=self.get_status_text(),
            bg="#111322",
            fg="#ffffff",
            font=("Segoe UI", 10),
            justify="left",
            anchor="w"
        )
        self.info_label.pack(fill=tk.X)

    def create_action_card(self, parent, title, desc, color, command):
        card = tk.Frame(
            parent,
            bg="#1a1b2e",
            padx=18,
            pady=18,
            highlightbackground="#2a2b3d",
            highlightthickness=1
        )

        tk.Label(
            card,
            text=title,
            bg="#1a1b2e",
            fg="#ffffff",
            font=("Segoe UI", 12, "bold")
        ).pack(anchor="w")

        tk.Label(
            card,
            text=desc,
            bg="#1a1b2e",
            fg="#a7abc3",
            font=("Segoe UI", 9),
            wraplength=260,
            justify="left"
        ).pack(anchor="w", pady=(8, 14))

        tk.Button(
            card,
            text="Thực hiện",
            command=command,
            bg=color,
            fg="white",
            bd=0,
            padx=14,
            pady=7,
            font=("Segoe UI", 9, "bold"),
            cursor="hand2"
        ).pack(anchor="w")

        return card

    def get_current_user(self):
        try:
            user_name = getattr(self.winfo_toplevel(), "user_name", "Không rõ")
            user_role = getattr(self.winfo_toplevel(), "user_role", "Không rõ")
            return user_name, user_role
        except:
            return "Không rõ", "Không rõ"

    def log_action(self, action, detail):
        try:
            user_name, user_role = self.get_current_user()
            self.db.add_system_log(user_name, user_role, action, detail)
        except:
            pass

    def get_status_text(self):
        db_exists = os.path.exists(self.db_file)
        db_size = os.path.getsize(self.db_file) if db_exists else 0

        backup_count = 0
        latest_backup = "Chưa có"

        try:
            files = [
                f for f in os.listdir(self.backup_dir)
                if f.lower().endswith(".db")
            ]
            backup_count = len(files)

            if files:
                files_full = [
                    os.path.join(self.backup_dir, f)
                    for f in files
                ]
                latest = max(files_full, key=os.path.getmtime)
                latest_backup = os.path.basename(latest)
        except:
            pass

        return (
            f"Database hiện tại: {self.db_file}\n"
            f"Trạng thái database: {'Có tồn tại' if db_exists else 'Không tìm thấy'}\n"
            f"Dung lượng database: {db_size:,} bytes\n"
            f"Thư mục backup: {os.path.abspath(self.backup_dir)}\n"
            f"Số bản backup: {backup_count}\n"
            f"Backup mới nhất: {latest_backup}"
        )

    def refresh_status(self):
        try:
            self.info_label.config(text=self.get_status_text())
        except:
            pass

    def backup_database(self):
        try:
            if not os.path.exists(self.db_file):
                messagebox.showerror(
                    "Lỗi",
                    f"Không tìm thấy file database: {self.db_file}"
                )
                return

            os.makedirs(self.backup_dir, exist_ok=True)

            timestamp = dt.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
            backup_name = f"backup_mobile_store_{timestamp}.db"
            backup_path = os.path.join(self.backup_dir, backup_name)

            try:
                self.db.conn.commit()
            except:
                pass

            shutil.copy2(self.db_file, backup_path)

            self.log_action(
                "Sao lưu dữ liệu",
                f"Đã sao lưu database thành file: {backup_path}"
            )

            self.refresh_status()

            messagebox.showinfo(
                "Sao lưu thành công",
                f"Đã sao lưu database thành công!\n\nFile backup:\n{backup_path}"
            )

        except Exception as e:
            messagebox.showerror(
                "Lỗi",
                f"Không thể sao lưu database.\nChi tiết: {e}"
            )

    def restore_database(self):
        try:
            file_path = filedialog.askopenfilename(
                title="Chọn file database backup để khôi phục",
                initialdir=self.backup_dir if os.path.exists(self.backup_dir) else ".",
                filetypes=[
                    ("Database files", "*.db"),
                    ("All files", "*.*")
                ]
            )

            if not file_path:
                return

            if not os.path.exists(file_path):
                messagebox.showerror("Lỗi", "File backup không tồn tại!")
                return

            confirm = messagebox.askyesno(
                "Xác nhận khôi phục",
                "Bạn có chắc chắn muốn khôi phục database từ file này không?\n\n"
                f"{file_path}\n\n"
                "Dữ liệu hiện tại sẽ bị thay bằng dữ liệu trong file backup.\n"
                "Sau khi khôi phục, bạn cần tắt app và mở lại."
            )

            if not confirm:
                return

            safety_dir = os.path.join(self.backup_dir, "before_restore")
            os.makedirs(safety_dir, exist_ok=True)

            timestamp = dt.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
            safety_backup = os.path.join(
                safety_dir,
                f"before_restore_{timestamp}.db"
            )

            try:
                self.db.conn.commit()
            except:
                pass

            if os.path.exists(self.db_file):
                shutil.copy2(self.db_file, safety_backup)

            try:
                self.db.conn.close()
            except:
                pass

            shutil.copy2(file_path, self.db_file)

            messagebox.showinfo(
                "Khôi phục thành công",
                "Đã khôi phục database thành công!\n\n"
                "App cần được tắt và mở lại để dữ liệu mới được nạp đúng.\n\n"
                f"Bản database trước khi khôi phục đã được lưu tại:\n{safety_backup}"
            )

        except Exception as e:
            messagebox.showerror(
                "Lỗi",
                f"Không thể khôi phục database.\nChi tiết: {e}"
            )

    def open_backup_folder(self):
        try:
            os.makedirs(self.backup_dir, exist_ok=True)
            folder_path = os.path.abspath(self.backup_dir)

            try:
                os.startfile(folder_path)
            except:
                messagebox.showinfo(
                    "Thư mục backup",
                    f"Thư mục backup nằm tại:\n{folder_path}"
                )

        except Exception as e:
            messagebox.showerror(
                "Lỗi",
                f"Không thể mở thư mục backup.\nChi tiết: {e}"
            )

class SystemLogsView(BaseView):
    def __init__(self, parent, db, ai=None):
        super().__init__(
            parent,
            db,
            "📜 Nhật ký hệ thống",
            "Theo dõi lịch sử đăng nhập, đăng xuất và thao tác quan trọng",
            ai
        )

        # log_cache lưu chi tiết theo ID thật
        # log_id_map lưu STT hiển thị -> ID thật
        self.log_cache = {}
        self.log_id_map = {}

        tool_frame = tk.Frame(self.content, bg="#0d0e18")
        tool_frame.pack(fill=tk.X, padx=20, pady=(0, 10))

        tk.Label(
            tool_frame,
            text="Tìm kiếm:",
            bg="#0d0e18",
            fg="#a7abc3",
            font=("Segoe UI", 9, "bold")
        ).pack(side=tk.LEFT, padx=(0, 6))

        self.search_var = tk.StringVar()

        search_entry = tk.Entry(
            tool_frame,
            textvariable=self.search_var,
            bg="#1a1b2e",
            fg="#ffffff",
            insertbackground="#ffffff",
            relief=tk.FLAT,
            font=("Segoe UI", 10),
            width=35
        )
        search_entry.pack(side=tk.LEFT, ipady=5, padx=(0, 10))

        tk.Label(
            tool_frame,
            text="Hành động:",
            bg="#0d0e18",
            fg="#a7abc3",
            font=("Segoe UI", 9, "bold")
        ).pack(side=tk.LEFT, padx=(5, 6))

        self.action_filter = tk.StringVar(value="Tất cả")

        action_cb = ttk.Combobox(
            tool_frame,
            textvariable=self.action_filter,
            values=[
                "Tất cả",
                "Đăng nhập",
                "Đăng xuất",
                "Thêm",
                "Sửa",
                "Xóa",
                "Đổi ảnh",
                "Xuất PDF",
                "Tài khoản",
                "Trả góp"
            ],
            state="readonly",
            width=14,
            font=("Segoe UI", 9)
        )
        action_cb.pack(side=tk.LEFT, ipady=3, padx=(0, 10))

        tk.Button(
            tool_frame,
            text="🔄 Làm mới",
            command=self.load_data,
            bg="#3b82f6",
            fg="white",
            bd=0,
            padx=12,
            pady=5,
            font=("Segoe UI", 9, "bold"),
            cursor="hand2"
        ).pack(side=tk.LEFT, padx=5)

        tk.Button(
            tool_frame,
            text="👁️ Chi tiết",
            command=self.show_detail,
            bg="#10b981",
            fg="white",
            bd=0,
            padx=12,
            pady=5,
            font=("Segoe UI", 9, "bold"),
            cursor="hand2"
        ).pack(side=tk.LEFT, padx=5)

        tk.Button(
            tool_frame,
            text="🗑️ Xóa nhật ký",
            command=self.clear_logs,
            bg="#ef4444",
            fg="white",
            bd=0,
            padx=12,
            pady=5,
            font=("Segoe UI", 9, "bold"),
            cursor="hand2"
        ).pack(side=tk.LEFT, padx=5)

        self.tree = self.create_tree(
            self.content,
            ("STT", "Người dùng", "Quyền", "Hành động", "Tóm tắt", "Thời gian")
        )

        self.tree.column("STT", width=60, stretch=tk.NO, anchor="center")
        self.tree.column("Người dùng", width=180, stretch=tk.NO)
        self.tree.column("Quyền", width=130, stretch=tk.NO, anchor="center")
        self.tree.column("Hành động", width=140, stretch=tk.NO)
        self.tree.column("Tóm tắt", width=420, stretch=tk.YES)
        self.tree.column("Thời gian", width=170, stretch=tk.NO, anchor="center")

        # Double click vào dòng cũng mở chi tiết
        self.tree.bind("<Double-1>", lambda e: self.show_detail())

        self.search_var.trace_add("write", lambda *_: self.load_data())
        self.action_filter.trace_add("write", lambda *_: self.load_data())

        self.load_data()

    def make_summary(self, action, detail):
        detail = str(detail).strip()
        action = str(action).strip()

        if not detail:
            return action

        # Với thao tác sửa, chỉ hiện phần trước dấu ":"
        if action.startswith("Sửa") and ":" in detail:
            return detail.split(":", 1)[0].strip()

        # Với thao tác thêm, chỉ hiện phần trước dấu " - " nếu có
        if action.startswith("Thêm") and " - " in detail:
            return detail.split(" - ", 1)[0].strip()

        # Với xuất PDF, đăng nhập, đăng xuất... giữ ngắn gọn
        if len(detail) > 80:
            return detail[:77] + "..."

        return detail

    def format_detail_text(self, detail):
        detail = str(detail).strip()

        if not detail:
            return "Không có nội dung chi tiết."

        # Nếu detail có nhiều thay đổi ngăn bằng dấu ; thì tách thành từng dòng cho dễ đọc
        if "; " in detail:
            first_part = ""
            changes_part = detail

            if ":" in detail:
                first_part, changes_part = detail.split(":", 1)
                first_part = first_part.strip()
                changes_part = changes_part.strip()

            changes = [c.strip() for c in changes_part.split(";") if c.strip()]

            if first_part:
                formatted = first_part + ":\n\n"
            else:
                formatted = ""

            for change in changes:
                formatted += f"• {change}\n"

            return formatted.strip()

        return detail

    def match_action_filter(self, action):
        selected = self.action_filter.get()
        action = str(action).strip()

        if selected == "Tất cả":
            return True

        if selected == "Đăng nhập":
            return action == "Đăng nhập"

        if selected == "Đăng xuất":
            return action == "Đăng xuất"

        if selected == "Thêm":
            return action.startswith("Thêm")

        if selected == "Sửa":
            return action.startswith("Sửa")

        if selected == "Xóa":
            return action.startswith("Xóa") or action.startswith("Xoá")

        if selected == "Đổi ảnh":
            return "Đổi ảnh" in action

        if selected == "Xuất PDF":
            return "PDF" in action or "Xuất" in action

        if selected == "Tài khoản":
            return "tài khoản" in action.lower() or "account" in action.lower()

        if selected == "Trả góp":
            return "trả góp" in action.lower() or "thu tiền" in action.lower() or "hoàn tác" in action.lower()

        return True

    def get_selected_log_id(self):
        selected = self.tree.selection()

        if not selected:
            return None

        values = self.tree.item(selected[0], "values")

        if not values:
            return None

        stt = str(values[0])
        return self.log_id_map.get(stt)

    def load_data(self):
        for i in self.tree.get_children():
            self.tree.delete(i)

        self.log_cache.clear()
        self.log_id_map.clear()

        keyword = self.search_var.get().strip()
        display_index = 1

        try:
            for row in self.db.get_system_logs(keyword):
                log_id, user_name, user_role, action, detail, created_at = row

                if not self.match_action_filter(action):
                    continue

                stt = str(display_index)

                self.log_id_map[stt] = str(log_id)

                self.log_cache[str(log_id)] = {
                    "id": log_id,
                    "user_name": user_name,
                    "user_role": user_role,
                    "action": action,
                    "detail": detail,
                    "created_at": created_at
                }

                summary = self.make_summary(action, detail)

                self.tree.insert(
                    "",
                    tk.END,
                    values=(
                        stt,
                        user_name,
                        user_role,
                        action,
                        summary,
                        created_at
                    )
                )

                display_index += 1

        except Exception as e:
            messagebox.showerror("Lỗi", f"Không thể tải nhật ký hệ thống: {e}")

    def show_detail(self):
        log_id = self.get_selected_log_id()

        if not log_id:
            messagebox.showwarning(
                "Chú ý",
                "Vui lòng chọn một dòng nhật ký trước khi xem chi tiết!"
            )
            return

        log = self.log_cache.get(str(log_id))

        if not log:
            messagebox.showerror("Lỗi", "Không tìm thấy dữ liệu chi tiết của nhật ký này!")
            return

        top = tk.Toplevel(self.winfo_toplevel())
        top.title(f"Chi tiết nhật ký #{log['id']}")
        top.geometry("720x520")
        top.configure(bg="#0d0e18")
        top.transient(self.winfo_toplevel())
        top.grab_set()

        container = tk.Frame(top, bg="#0d0e18", padx=25, pady=20)
        container.pack(fill=tk.BOTH, expand=True)

        tk.Label(
            container,
            text="CHI TIẾT NHẬT KÝ HỆ THỐNG",
            bg="#0d0e18",
            fg="#c4b5fd",
            font=("Segoe UI", 15, "bold")
        ).pack(anchor="w", pady=(0, 18))

        info_frame = tk.Frame(
            container,
            bg="#1a1b2e",
            padx=18,
            pady=14,
            highlightbackground="#2a2b3d",
            highlightthickness=1
        )
        info_frame.pack(fill=tk.X, pady=(0, 15))

        def add_info(label, value):
            row = tk.Frame(info_frame, bg="#1a1b2e")
            row.pack(fill=tk.X, pady=4)

            tk.Label(
                row,
                text=label,
                bg="#1a1b2e",
                fg="#a7abc3",
                font=("Segoe UI", 10, "bold"),
                width=14,
                anchor="w"
            ).pack(side=tk.LEFT)

            tk.Label(
                row,
                text=str(value),
                bg="#1a1b2e",
                fg="#ffffff",
                font=("Segoe UI", 10),
                anchor="w"
            ).pack(side=tk.LEFT, fill=tk.X, expand=True)

        add_info("Mã nhật ký:", f"#{log['id']}")
        add_info("Người dùng:", log["user_name"])
        add_info("Quyền:", log["user_role"])
        add_info("Hành động:", log["action"])
        add_info("Thời gian:", log["created_at"])

        tk.Label(
            container,
            text="Nội dung chi tiết:",
            bg="#0d0e18",
            fg="#a7abc3",
            font=("Segoe UI", 10, "bold")
        ).pack(anchor="w", pady=(0, 6))

        detail_box = tk.Text(
            container,
            bg="#111322",
            fg="#ffffff",
            insertbackground="#ffffff",
            relief=tk.FLAT,
            font=("Segoe UI", 10),
            wrap=tk.WORD,
            height=10,
            padx=12,
            pady=10
        )
        detail_box.pack(fill=tk.BOTH, expand=True)

        detail_text = self.format_detail_text(log["detail"])
        detail_box.insert(tk.END, detail_text)
        detail_box.config(state=tk.DISABLED)

        tk.Button(
            container,
            text="Đóng",
            command=top.destroy,
            bg="#7c3aed",
            fg="white",
            bd=0,
            padx=18,
            pady=8,
            font=("Segoe UI", 10, "bold"),
            cursor="hand2"
        ).pack(anchor="e", pady=(15, 0))

    def clear_logs(self):
        selected = self.tree.selection()

        # Nếu đang chọn 1 dòng thì xóa riêng dòng đó
        if selected:
            values = self.tree.item(selected[0], "values")

            if not values:
                return

            stt = str(values[0])
            log_id = self.log_id_map.get(stt)

            if not log_id:
                messagebox.showerror("Lỗi", "Không tìm thấy ID thật của nhật ký này!")
                return

            action = values[3] if len(values) > 3 else ""
            summary = values[4] if len(values) > 4 else ""

            if messagebox.askyesno(
                "Xác nhận xóa nhật ký",
                f"Bạn có chắc chắn muốn xóa dòng nhật ký này không?\n\n"
                f"STT: {stt}\n"
                f"Mã nhật ký thật: #{log_id}\n"
                f"Hành động: {action}\n"
                f"Tóm tắt: {summary}"
            ):
                try:
                    # Nếu database.py đã có hàm delete_system_log thì dùng hàm đó
                    if hasattr(self.db, "delete_system_log"):
                        self.db.delete_system_log(log_id)
                    else:
                        cur = self.db.conn.cursor()
                        cur.execute("DELETE FROM system_logs WHERE id=?", (log_id,))
                        self.db.conn.commit()

                    self.load_data()
                    messagebox.showinfo("Thành công", f"Đã xóa nhật ký #{log_id}!")
                except Exception as e:
                    messagebox.showerror("Lỗi", f"Không thể xóa dòng nhật ký: {e}")

            return

        # Nếu không chọn dòng nào thì xóa toàn bộ
        if messagebox.askyesno(
            "Xác nhận xóa tất cả",
            "Bạn chưa chọn dòng nhật ký nào.\n\n"
            "Bạn có chắc chắn muốn xóa TOÀN BỘ nhật ký hệ thống không?"
        ):
            try:
                self.db.clear_system_logs()
                self.load_data()
                messagebox.showinfo("Thành công", "Đã xóa toàn bộ nhật ký hệ thống!")
            except Exception as e:
                messagebox.showerror("Lỗi", f"Không thể xóa toàn bộ nhật ký: {e}")