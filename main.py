import tkinter as tk
from tkinter import ttk, simpledialog, messagebox
from datetime import datetime

from database import Database
from ai_assistant import MobileAssistant
from ui.theme import COLORS

from views.devices_view import DevicesView
from views.customers_view import CustomersView
from views.orders_view import OrdersView
from views.employees_view import EmployeesView
from views.services_view import ServicesView
from views.chatbot_view import ChatbotView
from views.analytics_view import AnalyticsView
from views.extra_views import (
    WarrantyView,
    InstallmentsView,
    ReportsView,
    AccountsView,
    SystemLogsView,
    BackupView,
)

APP_TITLE = "MobileViet - Quản lý cửa hàng"
DB_NAME = "mobile_store.db"

LOGIN_WIDTH = 420
LOGIN_HEIGHT = 500
MAIN_MIN_WIDTH = 1200
MAIN_MIN_HEIGHT = 720

DEMO_USERNAME = "admin"
DEMO_PASSWORD = "admin123"


class MobileStoreApp:
    def __init__(self, root):
        self.root = root
        self.root.title(APP_TITLE)
        self.root.configure(bg=COLORS["bg"])

        self.db = Database(DB_NAME)
        self.db.create_tables()

        self.ai = MobileAssistant(self.db)

        self.user_name = ""
        self.user_role = ""
        self.nav_buttons = {}
        self.status_after_id = None
        self.app_active = False

        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.show_login_screen()

    # =====================================================
    # TIỆN ÍCH CHUNG
    # =====================================================

    def clear_root(self):
        for widget in self.root.winfo_children():
            widget.destroy()

    def center_window(self, width, height):
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        x = int(screen_width / 2 - width / 2)
        y = int(screen_height / 2 - height / 2)
        self.root.geometry(f"{width}x{height}+{x}+{y}")

    def safe_log(self, action, detail):
        try:
            if self.user_name:
                self.db.add_system_log(
                    self.user_name,
                    self.user_role,
                    action,
                    detail
                )
        except Exception:
            pass

    def cancel_status_timer(self):
        if self.status_after_id:
            try:
                self.root.after_cancel(self.status_after_id)
            except Exception:
                pass

        self.status_after_id = None

    # =====================================================
    # LOGIN SCREEN
    # =====================================================

    def show_login_screen(self):
        self.app_active = False
        self.cancel_status_timer()
        self.clear_root()

        self.user_name = ""
        self.user_role = ""
        self.nav_buttons.clear()

        try:
            self.root.state("normal")
        except Exception:
            pass

        self.root.minsize(LOGIN_WIDTH, LOGIN_HEIGHT)
        self.center_window(LOGIN_WIDTH, LOGIN_HEIGHT)
        self.root.configure(bg="#070814")

        login_frame = tk.Frame(
            self.root,
            bg="#0d0e18",
            padx=40,
            pady=40
        )
        login_frame.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(
            login_frame,
            text="📱 MOBILEVIET",
            fg="#7c3aed",
            bg="#0d0e18",
            font=("Segoe UI", 18, "bold")
        ).pack(pady=(0, 10))

        tk.Label(
            login_frame,
            text="Hệ thống quản lý bán hàng thiết bị di động",
            fg=COLORS["muted"],
            bg="#0d0e18",
            font=("Segoe UI", 9)
        ).pack(pady=(0, 30))

        tk.Label(
            login_frame,
            text="Tên đăng nhập",
            fg="#ffffff",
            bg="#0d0e18",
            font=("Segoe UI", 9)
        ).pack(anchor="w")

        user_entry = tk.Entry(
            login_frame,
            bg="#1a1b2e",
            fg="#ffffff",
            insertbackground="#ffffff",
            relief=tk.FLAT,
            font=("Segoe UI", 11),
            width=28
        )
        user_entry.pack(pady=(5, 20), ipady=8)
        user_entry.insert(0, DEMO_USERNAME)

        tk.Label(
            login_frame,
            text="Mật khẩu",
            fg="#ffffff",
            bg="#0d0e18",
            font=("Segoe UI", 9)
        ).pack(anchor="w")

        pass_entry = tk.Entry(
            login_frame,
            bg="#1a1b2e",
            fg="#ffffff",
            insertbackground="#ffffff",
            relief=tk.FLAT,
            font=("Segoe UI", 11),
            width=28,
            show="*"
        )
        pass_entry.pack(pady=(5, 30), ipady=8)
        pass_entry.insert(0, DEMO_PASSWORD)

        def handle_login(event=None):
            username = user_entry.get().strip()
            password = pass_entry.get().strip()

            result = self.db.authenticate(username, password)

            if not result:
                messagebox.showerror("Lỗi", "Sai tên đăng nhập hoặc mật khẩu!")
                return

            self.user_name, self.user_role = result
            self.root.user_name = self.user_name
            self.root.user_role = self.user_role

            self.safe_log(
                "Đăng nhập",
                f"{self.user_name} đã đăng nhập vào hệ thống"
            )

            self.root.unbind("<Return>")
            self.build_main_ui()
            self.root.after(500, self.show_low_stock_alert)

        self.root.bind("<Return>", handle_login)
        pass_entry.focus()

        tk.Button(
            login_frame,
            text="ĐĂNG NHẬP HỆ THỐNG",
            command=handle_login,
            bg="#7c3aed",
            fg="#ffffff",
            relief=tk.FLAT,
            activebackground="#6d28d9",
            activeforeground="#ffffff",
            font=("Segoe UI", 10, "bold"),
            width=28,
            cursor="hand2"
        ).pack(ipady=8)

    # =====================================================
    # MAIN UI
    # =====================================================

    def build_main_ui(self):
        self.app_active = True
        self.cancel_status_timer()
        self.clear_root()

        self.root.minsize(MAIN_MIN_WIDTH, MAIN_MIN_HEIGHT)

        try:
            self.root.state("zoomed")
        except Exception:
            pass

        self.root.configure(bg=COLORS["bg"])

        self.build_top_bar()
        self.build_status_bar()
        self.build_sidebar()

        self.main_content = tk.Frame(self.root, bg=COLORS["bg"])
        self.main_content.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.show_view(DevicesView, "devices")
        self.update_status_bar()

    def logout(self):
        self.safe_log(
            "Đăng xuất",
            f"{self.user_name} đã đăng xuất khỏi hệ thống"
        )
        self.show_login_screen()

    def on_close(self):
        self.app_active = False
        self.cancel_status_timer()

        try:
            if self.user_name:
                self.db.add_system_log(
                    self.user_name,
                    self.user_role,
                    "Đăng xuất",
                    f"{self.user_name} đã thoát khỏi hệ thống"
                )
        except Exception:
            pass

        try:
            self.root.destroy()
        except Exception:
            pass

    def show_low_stock_alert(self):
        try:
            if not self.app_active:
                return

            if self.user_role != "Quản trị viên":
                return

            low_stock_items = self.db.low_stock_devices()

            if not low_stock_items:
                return

            message = "Các sản phẩm sau đang sắp hết hàng:\n\n"

            for name, stock in low_stock_items:
                message += f"• {name}: còn {stock} sản phẩm\n"

            message += "\nBạn nên kiểm tra và nhập thêm hàng."

            messagebox.showwarning("⚠️ Cảnh báo tồn kho thấp", message)

        except Exception:
            pass

    # =====================================================
    # TOP BAR
    # =====================================================

    def build_top_bar(self):
        self.top_bar = tk.Frame(
            self.root,
            bg="#0d0e18",
            height=44
        )
        self.top_bar.pack(side=tk.TOP, fill=tk.X)

        tk.Button(
            self.top_bar,
            text="Trợ giúp",
            command=self.show_about,
            fg=COLORS["muted"],
            bg="#0d0e18",
            activebackground="#15172a",
            activeforeground="#ffffff",
            relief=tk.FLAT,
            font=("Segoe UI", 10),
            padx=15,
            pady=5,
            cursor="hand2"
        ).pack(side=tk.LEFT, padx=(10, 5), pady=5)

        right = tk.Frame(self.top_bar, bg="#0d0e18")
        right.pack(side=tk.RIGHT, padx=14)

        tk.Label(
            right,
            text="● Online",
            fg=COLORS["green"],
            bg="#0d0e18",
            font=("Segoe UI", 10)
        ).pack(side=tk.LEFT, padx=8)

        tk.Button(
            right,
            text="🔑 API Key",
            command=self.set_api_key,
            bg="#15172a",
            fg="#d8d7ff",
            relief=tk.FLAT,
            font=("Segoe UI", 9),
            padx=12,
            pady=5,
            cursor="hand2"
        ).pack(side=tk.LEFT, padx=4)

        tk.Button(
            right,
            text="🚪 Đăng xuất",
            command=self.logout,
            bg="#ef4444",
            fg="#ffffff",
            relief=tk.FLAT,
            font=("Segoe UI", 9),
            padx=12,
            pady=5,
            cursor="hand2"
        ).pack(side=tk.LEFT, padx=4)

    def show_about(self):
        info = (
            "Phần mềm Quản lý Cửa hàng MobileViet\n"
            "Phiên bản: 1.2\n"
            "-----------------------------\n"
            f"Tài khoản: {self.user_name}\n"
            f"Quyền: {self.user_role}"
        )
        messagebox.showinfo("Thông tin", info)

    # =====================================================
    # SIDEBAR
    # =====================================================

    def build_sidebar(self):
        sidebar_container = tk.Frame(
            self.root,
            bg="#0d0e18",
            width=220
        )
        sidebar_container.pack(side=tk.LEFT, fill=tk.Y)
        sidebar_container.pack_propagate(False)

        self.sidebar_canvas = tk.Canvas(
            sidebar_container,
            bg="#0d0e18",
            highlightthickness=0,
            bd=0
        )
        self.sidebar_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        scrollbar = ttk.Scrollbar(
            sidebar_container,
            orient="vertical",
            command=self.sidebar_canvas.yview
        )
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.sidebar_canvas.configure(yscrollcommand=scrollbar.set)

        self.sidebar = tk.Frame(self.sidebar_canvas, bg="#0d0e18")
        canvas_window = self.sidebar_canvas.create_window(
            (0, 0),
            window=self.sidebar,
            anchor="nw"
        )

        self.sidebar.bind(
            "<Configure>",
            lambda e: self.sidebar_canvas.configure(
                scrollregion=self.sidebar_canvas.bbox("all")
            )
        )

        self.sidebar_canvas.bind(
            "<Configure>",
            lambda e: self.sidebar_canvas.itemconfig(
                canvas_window,
                width=e.width
            )
        )

        def on_mousewheel(event):
            self.sidebar_canvas.yview_scroll(
                int(-1 * (event.delta / 120)),
                "units"
            )

        sidebar_container.bind(
            "<Enter>",
            lambda e: self.sidebar_canvas.bind_all("<MouseWheel>", on_mousewheel)
        )
        sidebar_container.bind(
            "<Leave>",
            lambda e: self.sidebar_canvas.unbind_all("<MouseWheel>")
        )

        self.build_sidebar_content()

    def build_sidebar_content(self):
        brand = tk.Frame(self.sidebar, bg="#0d0e18")
        brand.pack(fill=tk.X, pady=(22, 10), padx=16)

        tk.Label(
            brand,
            text="📱 MobileViet",
            fg="#c4b5fd",
            bg="#0d0e18",
            font=("Segoe UI", 14, "bold")
        ).pack(anchor="w")

        self.add_nav_title("QUẢN LÝ")
        self.add_nav_button("📱  Thiết bị", "devices", lambda: self.show_view(DevicesView, "devices"))
        self.add_nav_button("👥  Khách hàng", "customers", lambda: self.show_view(CustomersView, "customers"))
        self.add_nav_button("🧾  Đơn hàng", "orders", lambda: self.show_view(OrdersView, "orders"))

        if self.is_admin():
            self.add_nav_button("👨‍💼  Nhân viên", "employees", lambda: self.show_view(EmployeesView, "employees"))

        self.add_nav_button("🔧  Bảo hành", "services", lambda: self.show_view(ServicesView, "services"))

        self.add_nav_title("MỞ RỘNG")
        self.add_nav_button("📅  Lịch bảo hành", "warranty", lambda: self.show_view(WarrantyView, "warranty"))
        self.add_nav_button("💳  Trả góp", "installments", lambda: self.show_view(InstallmentsView, "installments"))

        self.add_nav_title("AI — TƯ VẤN")
        self.add_nav_button("🤖  Chatbot tư vấn", "chatbot", lambda: self.show_view(ChatbotView, "chatbot"))

        if self.is_admin():
            self.add_nav_button("📊  AI phân tích", "analytics", lambda: self.show_view(AnalyticsView, "analytics"))

            self.add_nav_title("BÁO CÁO")
            self.add_nav_button("📈  Doanh thu", "reports", lambda: self.show_view(ReportsView, "reports"))

            self.add_nav_title("ADMIN")
            self.add_nav_button("🔑  Tài khoản", "accounts", lambda: self.show_view(AccountsView, "accounts"))
            self.add_nav_button("📜  Nhật ký hệ thống", "system_logs", lambda: self.show_view(SystemLogsView, "system_logs"))
            self.add_nav_button("💾  Sao lưu dữ liệu", "backup", lambda: self.show_view(BackupView, "backup"))

        tk.Frame(self.sidebar, bg="#0d0e18", height=40).pack()

    def is_admin(self):
        return self.user_role == "Quản trị viên"

    def add_nav_title(self, text):
        tk.Label(
            self.sidebar,
            text=text,
            fg="#575a70",
            bg="#0d0e18",
            font=("Segoe UI", 8, "bold"),
            padx=26,
            pady=8
        ).pack(anchor="w", pady=(10, 0))

    def add_nav_button(self, text, key, command):
        btn = tk.Button(
            self.sidebar,
            text=text,
            command=command,
            bg="#0d0e18",
            fg="#a7abc3",
            activebackground="#25145c",
            activeforeground="#ffffff",
            relief=tk.FLAT,
            anchor="w",
            font=("Segoe UI", 9),
            padx=22,
            pady=10,
            cursor="hand2"
        )
        btn.pack(fill=tk.X, padx=10, pady=1)
        self.nav_buttons[key] = btn

    # =====================================================
    # VIEW
    # =====================================================

    def show_view(self, view_class, nav_key):
        if not hasattr(self, "main_content"):
            return

        for widget in self.main_content.winfo_children():
            widget.destroy()

        view_class(self.main_content, self.db, self.ai)
        self.update_nav_state(nav_key)

    def update_nav_state(self, active_key):
        for key, button in list(self.nav_buttons.items()):
            try:
                if not button.winfo_exists():
                    del self.nav_buttons[key]
                    continue

                button.configure(
                    bg="#5620d8" if key == active_key else "#0d0e18",
                    fg="#ffffff" if key == active_key else "#a7abc3"
                )
            except Exception:
                pass

    # =====================================================
    # STATUS BAR
    # =====================================================

    def build_status_bar(self):
        self.status = tk.Frame(
            self.root,
            bg="#0d0e18",
            height=28
        )
        self.status.pack(side=tk.BOTTOM, fill=tk.X)

        self.status_left = tk.Label(
            self.status,
            fg="#d6d6e9",
            bg="#0d0e18",
            font=("Segoe UI", 9)
        )
        self.status_left.pack(side=tk.LEFT, padx=10)

        self.status_right = tk.Label(
            self.status,
            fg="#d6d6e9",
            bg="#0d0e18",
            font=("Segoe UI", 9)
        )
        self.status_right.pack(side=tk.RIGHT, padx=12)

    def update_status_bar(self):
        if not self.app_active:
            return

        try:
            count = self.db.count("devices")
            sold = self.db.count_sold_devices()
            revenue = self.db.total_revenue()

            if self.is_admin():
                info_text = (
                    f"Tổng: {count} thiết bị | "
                    f"Đã bán: {sold} | "
                    f"Doanh thu: {revenue:,.0f}đ"
                )
            else:
                info_text = f"Tổng: {count} thiết bị trong danh mục (Đang trực ca)"

            self.status_left.configure(text=info_text)

            self.status_right.configure(
                text=(
                    f"{self.user_name} [{self.user_role}]   "
                    f"{datetime.now().strftime('%d/%m/%Y %H:%M:%S')}"
                )
            )

            self.status_after_id = self.root.after(
                1000,
                self.update_status_bar
            )

        except tk.TclError:
            return
        except Exception:
            return

    # =====================================================
    # API KEY
    # =====================================================

    def set_api_key(self):
        api_key = simpledialog.askstring(
            "Cấu hình API Key",
            "Nhập API Key OpenRouter:"
        )

        if not api_key:
            return

        api_key = api_key.strip()
        ok, message = self.ai.test_key(api_key)

        if ok:
            self.ai.set_key(api_key)
            messagebox.showinfo(
                "Thành công",
                "API Key OpenRouter hợp lệ, đã kích hoạt trợ lý AI!"
            )
        else:
            messagebox.showerror(
                "API Key không hợp lệ",
                message
            )


if __name__ == "__main__":
    root = tk.Tk()
    app = MobileStoreApp(root)
    root.mainloop()