import tkinter as tk
from tkinter import messagebox, ttk
from ui.base_view import BaseView
from ui.theme import COLORS
from forms.service_form import ServiceForm
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import datetime 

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

        # --- ĐÃ SỬA: TÁCH RIÊNG CÁC LỆNH TẠO BẢNG ĐỂ TRÁNH LỖI NGẦM ---
        try:
            self.db.conn.execute("CREATE TABLE IF NOT EXISTS installment_tracking (order_id INTEGER PRIMARY KEY, total_months INTEGER, paid_months INTEGER, prepay_percent INTEGER DEFAULT 30)")
            self.db.conn.commit()
        except: pass
        
        try:
            self.db.conn.execute("ALTER TABLE installment_tracking ADD COLUMN prepay_percent INTEGER DEFAULT 30")
            self.db.conn.commit()
        except: pass

        try:
            self.db.conn.execute("CREATE TABLE IF NOT EXISTS installment_logs (id INTEGER PRIMARY KEY AUTOINCREMENT, order_id INTEGER, customer_name TEXT, month_index INTEGER, amount REAL, pay_date DATETIME DEFAULT CURRENT_TIMESTAMP)")
            self.db.conn.commit()
        except: pass

        calc_frame = tk.Frame(self.content, bg="#1a1b2e", highlightbackground="#2a2b3d", highlightthickness=1)
        calc_frame.pack(fill=tk.X, padx=20, pady=10)

        input_frame = tk.Frame(calc_frame, bg="#1a1b2e", padx=20, pady=20)
        input_frame.pack(side=tk.LEFT, fill=tk.Y)

        tk.Label(input_frame, text="Giá thiết bị (VNĐ):", bg="#1a1b2e", fg="#a7abc3", font=("Segoe UI", 9)).grid(row=0, column=0, sticky="w", pady=5)
        self.price_var = tk.StringVar()
        tk.Entry(input_frame, textvariable=self.price_var, width=22, bg="#0d0e18", fg="white", insertbackground="white", bd=0, font=("Segoe UI", 11)).grid(row=0, column=1, pady=5, padx=(10,0), ipady=4)

        tk.Label(input_frame, text="Trả trước (%):", bg="#1a1b2e", fg="#a7abc3", font=("Segoe UI", 9)).grid(row=1, column=0, sticky="w", pady=5)
        self.prepay_var = tk.StringVar(value="30")
        ttk.Combobox(input_frame, textvariable=self.prepay_var, values=["0", "10", "20", "30", "40", "50", "70"], width=20, state="readonly", font=("Segoe UI", 10)).grid(row=1, column=1, pady=5, padx=(10,0))

        tk.Label(input_frame, text="Kỳ hạn (Tháng):", bg="#1a1b2e", fg="#a7abc3", font=("Segoe UI", 9)).grid(row=2, column=0, sticky="w", pady=5)
        self.months_var = tk.StringVar(value="12")
        ttk.Combobox(input_frame, textvariable=self.months_var, values=["3", "6", "9", "12", "18", "24"], width=20, state="readonly", font=("Segoe UI", 10)).grid(row=2, column=1, pady=5, padx=(10,0))

        tk.Label(input_frame, text="Lãi suất (%/tháng):", bg="#1a1b2e", fg="#a7abc3", font=("Segoe UI", 9)).grid(row=3, column=0, sticky="w", pady=5)
        self.rate_var = tk.StringVar(value="1.5")
        tk.Entry(input_frame, textvariable=self.rate_var, width=22, bg="#0d0e18", fg="white", insertbackground="white", bd=0, font=("Segoe UI", 11)).grid(row=3, column=1, pady=5, padx=(10,0), ipady=4)

        tk.Button(input_frame, text="🧮 Tính toán ngay", command=self.calculate, bg="#8b5cf6", fg="white", bd=0, padx=20, pady=8, font=("Segoe UI", 10, "bold"), cursor="hand2").grid(row=4, column=0, columnspan=2, pady=(15, 0), sticky="ew")

        res_frame = tk.Frame(calc_frame, bg="#2a2b3d", padx=30, pady=30)
        res_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.lbl_month_pay = tk.Label(res_frame, text="0đ", bg="#2a2b3d", fg="#10b981", font=("Segoe UI", 28, "bold"))
        self.lbl_month_pay.pack(pady=(0, 5))
        tk.Label(res_frame, text="SỐ TIỀN GÓP MỖI THÁNG", bg="#2a2b3d", fg="#a7abc3", font=("Segoe UI", 10, "bold")).pack(pady=(0, 20))

        detail_frame = tk.Frame(res_frame, bg="#2a2b3d")
        detail_frame.pack(fill=tk.X)

        self.lbl_prepay_amt = tk.Label(detail_frame, text="Cần trả trước: 0đ", bg="#2a2b3d", fg="#ffffff", font=("Segoe UI", 11))
        self.lbl_prepay_amt.pack(anchor="w", pady=4)
        self.lbl_total_interest = tk.Label(detail_frame, text="Tổng tiền lãi phải chịu: 0đ", bg="#2a2b3d", fg="#ef4444", font=("Segoe UI", 11))
        self.lbl_total_interest.pack(anchor="w", pady=4)
        self.lbl_total_pay = tk.Label(detail_frame, text="Tổng tiền gốc + lãi: 0đ", bg="#2a2b3d", fg="#3b82f6", font=("Segoe UI", 11, "bold"))
        self.lbl_total_pay.pack(anchor="w", pady=4)

        self.price_var.trace_add("write", lambda *_: self.calculate())
        self.prepay_var.trace_add("write", lambda *_: self.calculate())
        self.months_var.trace_add("write", lambda *_: self.calculate())
        self.rate_var.trace_add("write", lambda *_: self.calculate())

        list_frame = tk.Frame(self.content, bg="#0d0e18")
        list_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 10))

        tool_frame = tk.Frame(list_frame, bg="#0d0e18")
        tool_frame.pack(fill=tk.X, pady=(10, 5))
        tk.Label(tool_frame, text="📋 Danh sách Hồ sơ Đơn hàng Trả góp", bg="#0d0e18", fg="#c4b5fd", font=("Segoe UI", 12, "bold")).pack(side=tk.LEFT)
        
        tk.Button(tool_frame, text="🗑️ Xóa hồ sơ đã xong", command=self.delete_completed, bg="#ef4444", fg="white", bd=0, padx=15, pady=4, font=("Segoe UI", 9, "bold"), cursor="hand2").pack(side=tk.RIGHT, padx=(10, 0))
        tk.Button(tool_frame, text="📜 Lịch sử Trả góp", command=self.show_history, bg="#3b82f6", fg="white", bd=0, padx=15, pady=4, font=("Segoe UI", 9, "bold"), cursor="hand2").pack(side=tk.RIGHT, padx=(10, 0))
        tk.Button(tool_frame, text="👁️ Xem hồ sơ & Thu tiền", command=self.show_details, bg="#10b981", fg="white", bd=0, padx=15, pady=4, font=("Segoe UI", 9, "bold"), cursor="hand2").pack(side=tk.RIGHT)

        self.tree = self.create_tree(list_frame, ("ID Đơn", "Khách hàng", "Sản phẩm", "Tổng tiền", "Góp 1 Tháng", "Còn nợ", "Tiến độ", "Đến hạn"))
        self.tree.column("ID Đơn", width=60, stretch=tk.NO)
        self.tree.column("Khách hàng", width=160, stretch=tk.YES)
        self.tree.column("Sản phẩm", width=180, stretch=tk.YES)
        self.tree.column("Tổng tiền", width=110, stretch=tk.NO)
        self.tree.column("Góp 1 Tháng", width=110, stretch=tk.NO)
        self.tree.column("Còn nợ", width=110, stretch=tk.NO)
        self.tree.column("Tiến độ", width=100, stretch=tk.NO, anchor="center")
        self.tree.column("Đến hạn", width=100, stretch=tk.NO, anchor="center")

        self.load_data()

    def calculate(self):
        try:
            price_str = self.price_var.get().replace(",", "").replace(".", "").strip()
            if not price_str: 
                self.lbl_month_pay.configure(text="0đ")
                self.lbl_prepay_amt.configure(text="Cần trả trước: 0đ")
                self.lbl_total_interest.configure(text="Tổng tiền lãi phải chịu: 0đ")
                self.lbl_total_pay.configure(text="Tổng tiền gốc + lãi: 0đ")
                return
            
            price = float(price_str)
            try: prepay_percent = float(self.prepay_var.get())
            except: prepay_percent = 30
            try: months = int(self.months_var.get())
            except: months = 12
            try: rate = float(self.rate_var.get()) / 100
            except: rate = 0.015

            prepay_amt = price * (prepay_percent / 100)
            loan_amt = price - prepay_amt
            total_interest = loan_amt * rate * months
            total_pay = loan_amt + total_interest
            month_pay = total_pay / months if months > 0 else 0

            self.lbl_month_pay.configure(text=f"{month_pay:,.0f}đ".replace(",", "."))
            self.lbl_prepay_amt.configure(text=f"Cần trả trước ({prepay_percent}%): {prepay_amt:,.0f}đ".replace(",", "."))
            self.lbl_total_interest.configure(text=f"Tổng tiền lãi phải chịu: {total_interest:,.0f}đ".replace(",", "."))
            self.lbl_total_pay.configure(text=f"Tổng tiền gốc + lãi: {total_pay:,.0f}đ".replace(",", "."))
        except Exception: pass

    def load_data(self):
        for i in self.tree.get_children(): self.tree.delete(i)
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
                        
                        cur.execute("SELECT total_months, paid_months, prepay_percent FROM installment_tracking WHERE order_id=?", (order_id,))
                        track = cur.fetchone()
                        
                        if track and track[0] == -1: continue 
                            
                        if not track:
                            total_months, paid_months, prepay_percent = 12, 0, 30
                        else:
                            total_months, paid_months, prepay_percent = track

                        due_date_str = "Chưa rõ"
                        try:
                            base_date = datetime.datetime.strptime(created_at[:10], "%Y-%m-%d")
                            next_date = base_date + datetime.timedelta(days=30 * (paid_months + 1))
                            due_date_str = next_date.strftime("%d/%m/%Y")
                        except: pass

                        prepay = total * (prepay_percent / 100) 
                        loan = total - prepay
                        monthly_pay = loan / total_months if total_months > 0 else 0
                        
                        paid = prepay + (monthly_pay * paid_months)
                        debt = total - paid
                        if debt <= 0: debt = 0 
                        
                        total_str = f"{total:,.0f}đ".replace(",", ".")
                        monthly_str = f"{monthly_pay:,.0f}đ".replace(",", ".") 
                        debt_str = f"{debt:,.0f}đ".replace(",", ".")
                        progress_str = f"{paid_months} / {total_months} tháng"
                        
                        new_r = [order_id, row[1], row[2], total_str, monthly_str, debt_str, progress_str, due_date_str]
                        self.tree.insert("", tk.END, values=new_r)
                    except: pass
        except Exception as e: pass

    def show_history(self):
        top = tk.Toplevel(self.winfo_toplevel())
        top.title("Lịch sử Trả góp & Hồ sơ")
        top.geometry("850x550")
        top.configure(bg="#0d0e18")
        top.transient(self.winfo_toplevel())
        
        notebook = ttk.Notebook(top)
        notebook.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        tab1 = tk.Frame(notebook, bg="#1a1b2e")
        tab2 = tk.Frame(notebook, bg="#1a1b2e")
        notebook.add(tab1, text="💵 Nhật ký thu tiền hàng tháng")
        notebook.add(tab2, text="✅ Danh sách Hồ sơ đã xong/xóa")
        
        tree_logs = self.create_tree(tab1, ("Mã Đơn", "Khách hàng", "Kỳ thanh toán", "Số tiền thu", "Ngày giờ thu"))
        tree_logs.column("Mã Đơn", width=80, stretch=tk.NO)
        tree_logs.column("Khách hàng", width=250, stretch=tk.YES)
        tree_logs.column("Kỳ thanh toán", width=150, stretch=tk.NO)
        tree_logs.column("Số tiền thu", width=150, stretch=tk.NO)
        tree_logs.column("Ngày giờ thu", width=180, stretch=tk.NO)
        
        try:
            cur = self.db.conn.cursor()
            cur.execute("SELECT order_id, customer_name, month_index, amount, pay_date FROM installment_logs ORDER BY id DESC")
            for r in cur.fetchall():
                amt = f"{r[3]:,.0f}đ".replace(",", ".")
                tree_logs.insert("", tk.END, values=(f"#{r[0]}", r[1], f"Tháng thứ {r[2]}", amt, r[4]))
        except: pass

        tree_comp = self.create_tree(tab2, ("Mã Đơn", "Khách hàng", "Sản phẩm", "Tổng tiền", "Ngày lập HĐ"))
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
                cur.execute("SELECT total_months FROM installment_tracking WHERE order_id=?", (oid,))
                track = cur.fetchone()
                if track and track[0] == -1: 
                    total_str = f"{float(row[4]):,.0f}đ".replace(",", ".")
                    tree_comp.insert("", tk.END, values=(f"#{oid}", row[1], row[2], total_str, row[7]))
        except: pass

    def delete_completed(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Chú ý", "Vui lòng click chọn một khách hàng trong danh sách trước khi xóa!")
            return
        values = self.tree.item(selected[0], 'values')
        order_id = values[0]
        
        cur = self.db.conn.cursor()
        cur.execute("SELECT total_months, paid_months FROM installment_tracking WHERE order_id=?", (order_id,))
        track = cur.fetchone()
        
        if not track:
            track = (12, 12)
            self.db.conn.execute("INSERT INTO installment_tracking (order_id, total_months, paid_months, prepay_percent) VALUES (?, ?, ?, ?)", (order_id, 12, 12, 30))
            self.db.conn.commit()
            
        if track and track[1] >= track[0]:
            if messagebox.askyesno("Xác nhận", f"Bạn có chắc chắn muốn dọn dẹp hồ sơ của {values[1]} không?\n\n(Hồ sơ sẽ được chuyển vào mục Lịch sử, báo cáo Doanh thu vẫn giữ nguyên)"):
                self.db.conn.execute("UPDATE installment_tracking SET total_months = -1 WHERE order_id=?", (order_id,))
                self.db.conn.commit()
                self.load_data()
                messagebox.showinfo("Thành công", "Đã dọn dẹp hồ sơ hoàn tất!")
        else:
            messagebox.showwarning("Từ chối", f"Khách hàng {values[1]} CHƯA thanh toán xong!\nKhông thể xóa hồ sơ khi vẫn còn nợ.")

    def show_details(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Chú ý", "Vui lòng click chọn một khách hàng trong danh sách để xem hồ sơ!")
            return
        try:
            values = self.tree.item(selected[0], 'values')
            order_id = values[0]
            
            cur = self.db.conn.cursor()
            cur.execute("SELECT total_months, paid_months, prepay_percent FROM installment_tracking WHERE order_id=?", (order_id,))
            track = cur.fetchone()
            
            if not track: 
                total_months, paid_months, prepay_percent = 12, 0, 30
                self.db.conn.execute("INSERT INTO installment_tracking (order_id, total_months, paid_months, prepay_percent) VALUES (?, ?, ?, ?)", (order_id, 12, 0, 30))
                self.db.conn.commit()
            else:
                total_months, paid_months, prepay_percent = track
            
            top = tk.Toplevel(self.winfo_toplevel())
            top.title(f"Hồ sơ trả góp: {values[1]}")
            top.geometry("450x600")
            top.configure(bg="#0d0e18")
            top.transient(self.winfo_toplevel())
            top.grab_set()

            tk.Label(top, text="HỒ SƠ KHÁCH HÀNG", fg="#7c3aed", bg="#0d0e18", font=("Segoe UI", 16, "bold")).pack(pady=(25, 15))
            
            info_frame = tk.Frame(top, bg="#1a1b2e", padx=20, pady=20, highlightbackground="#2a2b3d", highlightthickness=1)
            info_frame.pack(fill=tk.X, padx=30)
            
            def add_info(label, value, color="#ffffff", bold=False):
                f = tk.Frame(info_frame, bg="#1a1b2e")
                f.pack(fill=tk.X, pady=6)
                tk.Label(f, text=label, fg="#a7abc3", bg="#1a1b2e", font=("Segoe UI", 10)).pack(side=tk.LEFT)
                font_st = ("Segoe UI", 11, "bold") if bold else ("Segoe UI", 11)
                tk.Label(f, text=value, fg=color, bg="#1a1b2e", font=font_st).pack(side=tk.RIGHT)
                
            add_info("Mã đơn hàng:", f"#{order_id}")
            add_info("Tên khách hàng:", values[1])
            add_info("Sản phẩm mua:", values[2])
            add_info("Tiến độ thanh toán:", f"{paid_months} / {total_months} tháng", color="#f59e0b", bold=True)
            
            tk.Frame(info_frame, height=1, bg="#2a2b3d").pack(fill=tk.X, pady=10)
            add_info("Tổng giá trị:", values[3], bold=True)
            
            total = float(str(values[3]).replace(".", "").replace(",", "").replace("đ", "").strip())
            prepay = total * (prepay_percent / 100)
            loan = total - prepay
            monthly_pay = loan / total_months if total_months > 0 else 0
            
            add_info(f"Cần đưa trước ({prepay_percent}%):", f"{prepay:,.0f}đ".replace(",", "."), bold=True)
            add_info("Số tiền góp 1 tháng:", values[4], color="#3b82f6", bold=True)
            
            tk.Frame(info_frame, height=1, bg="#2a2b3d").pack(fill=tk.X, pady=10)
            add_info("Công nợ hiện tại:", values[5], color="#ef4444", bold=True)
            
            def collect_money():
                if paid_months >= total_months:
                    messagebox.showinfo("Hoàn tất", f"🎉 Khách hàng {values[1]} đã hoàn thành trả góp.\nHãy bấm nút 'Xóa hồ sơ' ở ngoài danh sách để dọn dẹp.", parent=top)
                    return
                try:
                    self.db.conn.execute("UPDATE installment_tracking SET paid_months = paid_months + 1 WHERE order_id=?", (order_id,))
                    self.db.conn.execute("INSERT INTO installment_logs (order_id, customer_name, month_index, amount, pay_date) VALUES (?, ?, ?, ?, datetime('now', 'localtime'))", (order_id, values[1], paid_months + 1, monthly_pay))
                    self.db.conn.commit()
                    messagebox.showinfo("Thành công", f"✅ Đã thu tiền thành công tháng thứ {paid_months + 1} của khách hàng {values[1]}.\nCông nợ đã được trừ tự động vào hệ thống!", parent=top)
                    self.load_data()
                    top.destroy()
                except Exception as e:
                    messagebox.showerror("Lỗi", f"Không thể lưu dữ liệu: {e}", parent=top)
                
            btn_text = "💵 XÁC NHẬN THU TIỀN KỲ NÀY" if paid_months < total_months else "HOÀN THÀNH TRẢ GÓP"
            btn_color = "#10b981" if paid_months < total_months else "#6f7288"
            tk.Button(top, text=btn_text, command=collect_money, bg=btn_color, fg="white", font=("Segoe UI", 11, "bold"), pady=12, bd=0, cursor="hand2").pack(fill=tk.X, padx=30, pady=(30, 0))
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
        super().__init__(parent, db, "📈 Dashboard Báo Cáo", "Tổng hợp doanh thu và biểu đồ phân tích sản phẩm", ai)
        summary = self.db.analytics_summary()
        best_sellers = self.db.best_sellers()
        cards_frame = tk.Frame(self.content, bg=COLORS["bg"])
        cards_frame.pack(fill=tk.X, pady=(0, 15))
        def create_card(parent, title, value, color):
            card = tk.Frame(parent, bg="#1a1b2e", padx=20, pady=20)
            card.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
            tk.Label(card, text=title, fg="#a7abc3", bg="#1a1b2e", font=("Segoe UI", 10, "bold")).pack(anchor="w")
            tk.Label(card, text=value, fg=color, bg="#1a1b2e", font=("Segoe UI", 20, "bold")).pack(anchor="w", pady=(5, 0))
        create_card(cards_frame, "💰 TỔNG DOANH THU", f"{summary['revenue']:,.0f}đ", "#10b981")
        create_card(cards_frame, "📦 TỔNG ĐƠN HÀNG", str(summary['orders']), "#3b82f6")
        create_card(cards_frame, "📱 TỔNG THIẾT BỊ", str(summary['total_devices']), "#8b5cf6")
        create_card(cards_frame, "⚠️ TỒN KHO THẤP", str(summary['low_stock']), "#ef4444")
        chart_frame = tk.Frame(self.content, bg="#1a1b2e", padx=20, pady=20)
        chart_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        tk.Label(chart_frame, text="📊 TOP 5 SẢN PHẨM BÁN CHẠY NHẤT", fg="#ffffff", bg="#1a1b2e", font=("Segoe UI", 12, "bold")).pack(pady=(0, 5))
        if best_sellers:
            names = [item[0][:20] + '...' if len(item[0])>20 else item[0] for item in best_sellers]
            sold = [item[1] for item in best_sellers]
            plt.style.use('dark_background')
            fig, ax = plt.subplots(figsize=(8, 4), dpi=100)
            fig.patch.set_facecolor('#1a1b2e')
            ax.set_facecolor('#1a1b2e')
            bars = ax.bar(names, sold, color='#7c3aed', width=0.4)
            ax.set_xticks(range(len(names)))
            ax.set_xticklabels(names, rotation=15, ha='right')
            for bar in bars:
                yval = bar.get_height()
                ax.text(bar.get_x() + bar.get_width()/2, yval + 0.05, int(yval), ha='center', va='bottom', color='white', fontweight='bold', fontsize=10)
            ax.spines['top'].set_visible(False)
            ax.spines['right'].set_visible(False)
            ax.spines['left'].set_color('#575a70')
            ax.spines['bottom'].set_color('#575a70')
            ax.tick_params(axis='x', colors='#a7abc3', labelsize=10)
            ax.tick_params(axis='y', colors='#a7abc3', labelsize=10)
            plt.tight_layout()
            fig.subplots_adjust(bottom=0.25) 
            canvas = FigureCanvasTkAgg(fig, master=chart_frame)
            canvas.draw()
            canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        else:
            tk.Label(chart_frame, text="Chưa có dữ liệu bán hàng để vẽ biểu đồ.", fg="#a7abc3", bg="#1a1b2e", font=("Segoe UI", 11)).pack(expand=True)

class EmployeeReportsView(BaseView):
    def __init__(self, parent, db, ai=None):
        super().__init__(parent, db, "👥 Báo cáo nhân viên", "Tình hình nhân sự và chi phí lương", ai)
        tree = self.create_tree(self.content, ("ID", "Họ tên", "Chức vụ", "SĐT", "Lương", "Trạng thái"))
        tree.column("ID", width=60, stretch=tk.NO)
        tree.column("Họ tên", width=300, stretch=tk.YES)
        tree.column("Chức vụ", width=150, stretch=tk.NO)
        tree.column("SĐT", width=150, stretch=tk.NO)
        tree.column("Lương", width=150, stretch=tk.NO)
        tree.column("Trạng thái", width=150, stretch=tk.YES)
        for row in self.db.get_employee_report(): tree.insert("", tk.END, values=row)

class AccountsView(BaseView):
    def __init__(self, parent, db, ai=None):
        super().__init__(parent, db, "🔑 Quản lý tài khoản", "Danh sách phân quyền tài khoản đăng nhập hệ thống", ai)
        self.search_var, _ = self.create_toolbar(self.content, add_cmd=self.add_item, edit_cmd=self.edit_item, delete_cmd=self.delete_item, refresh_cmd=self.load_data)
        self.tree = self.create_tree(self.content, ("ID", "Tên đăng nhập", "Họ và tên", "Quyền hạn"))
        self.tree.column("ID", width=80, minwidth=80, stretch=False, anchor="center")
        self.tree.column("Tên đăng nhập", width=250, minwidth=250, stretch=False)
        self.tree.column("Họ và tên", width=300, minwidth=300, stretch=True)
        self.tree.column("Quyền hạn", width=200, minwidth=200, stretch=False, anchor="center")
        self.search_var.trace_add("write", lambda *_: self.load_data(self.search_var.get()))
        self.load_data()

    def load_data(self, keyword=""):
        for i in self.tree.get_children(): self.tree.delete(i)
        try:
            keyword_search = f"%{keyword}%"
            cur = self.db.conn.cursor()
            cur.execute("SELECT id, username, full_name, role FROM accounts WHERE username LIKE ? OR full_name LIKE ? ORDER BY id ASC", (keyword_search, keyword_search))
            for row in cur.fetchall(): self.tree.insert("", tk.END, values=row)
        except Exception as e: print("Lỗi tải danh sách tài khoản:", e)

    def add_item(self): self.show_account_form()

    def edit_item(self):
        if item_id := self.get_selected_id(self.tree): self.show_account_form(item_id)

    def delete_item(self):
        item_id = self.get_selected_id(self.tree)
        if item_id:
            if str(item_id) == "1":
                messagebox.showwarning("Cảnh báo", "Không được phép xoá tài khoản Admin gốc của hệ thống!")
                return
            if messagebox.askyesno("Xác nhận", "Bạn có chắc chắn muốn xóa tài khoản này?"):
                self.db.conn.execute("DELETE FROM accounts WHERE id=?", (item_id,))
                self.db.conn.commit()
                self.load_data()

    def show_account_form(self, account_id=None):
        form = tk.Toplevel(self.winfo_toplevel())
        form.title("Cập nhật Tài khoản" if account_id else "Thêm Tài khoản mới")
        form.geometry("450x450")
        form.configure(bg="#0d0e18")
        form.transient(self.winfo_toplevel())
        form.grab_set()

        content = tk.Frame(form, bg="#0d0e18", padx=30, pady=20)
        content.pack(fill=tk.BOTH, expand=True)

        tk.Label(content, text="THÔNG TIN TÀI KHOẢN", fg="#7c3aed", bg="#0d0e18", font=("Segoe UI", 14, "bold")).pack(pady=(0, 20))

        user_var = tk.StringVar()
        pass_var = tk.StringVar()
        name_var = tk.StringVar()
        role_var = tk.StringVar(value="Nhân viên")

        if account_id:
            cur = self.db.conn.cursor()
            cur.execute("SELECT username, password, full_name, role FROM accounts WHERE id=?", (account_id,))
            row = cur.fetchone()
            if row:
                user_var.set(row[0])
                pass_var.set(row[1])
                name_var.set(row[2])
                role_var.set(row[3])

        def create_input(label_text, var):
            tk.Label(content, text=label_text, fg="#a7abc3", bg="#0d0e18", font=("Segoe UI", 10)).pack(anchor="w")
            entry = tk.Entry(content, textvariable=var, bg="#1a1b2e", fg="#ffffff", insertbackground="#ffffff", relief=tk.FLAT, font=("Segoe UI", 11))
            entry.pack(fill=tk.X, pady=(5, 15), ipady=5)
            return entry

        create_input("Tên đăng nhập (Username)", user_var)
        create_input("Mật khẩu (Password)", pass_var)
        create_input("Họ và tên người dùng", name_var)

        tk.Label(content, text="Quyền hạn", fg="#a7abc3", bg="#0d0e18", font=("Segoe UI", 10)).pack(anchor="w")
        role_cb = ttk.Combobox(content, textvariable=role_var, values=["Quản trị viên", "Nhân viên"], state="readonly", font=("Segoe UI", 11))
        role_cb.pack(fill=tk.X, pady=(5, 20), ipady=5)

        def save_account():
            u, p, n, r = user_var.get().strip(), pass_var.get().strip(), name_var.get().strip(), role_var.get()
            if not u or not p or not n:
                messagebox.showerror("Lỗi", "Vui lòng nhập đầy đủ thông tin!", parent=form)
                return
            try:
                if account_id: self.db.conn.execute("UPDATE accounts SET username=?, password=?, full_name=?, role=? WHERE id=?", (u, p, n, r, account_id))
                else: self.db.conn.execute("INSERT INTO accounts (username, password, full_name, role) VALUES (?,?,?,?)", (u, p, n, r))
                self.db.conn.commit()
                self.load_data() 
                form.destroy()   
                messagebox.showinfo("Thành công", "Lưu thông tin tài khoản thành công!")
            except Exception as e:
                messagebox.showerror("Lỗi", f"Tên đăng nhập đã tồn tại hoặc có lỗi xảy ra!\nChi tiết: {e}", parent=form)

        tk.Button(content, text="💾 LƯU TÀI KHOẢN", command=save_account, bg="#7c3aed", fg="#ffffff", activebackground="#6d28d9", activeforeground="#ffffff", relief=tk.FLAT, font=("Segoe UI", 10, "bold"), cursor="hand2").pack(fill=tk.X, ipady=8)