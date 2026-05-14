import datetime
import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from ui.base_view import BaseView
from ui.theme import COLORS


class AnalyticsView(BaseView):
    def __init__(self, parent, db, ai=None):
        super().__init__(
            parent,
            db,
            "🤖 AI Phân tích kinh doanh",
            "OpenRouter AI phân tích dữ liệu, gợi ý nhập hàng và đề xuất chiến lược kinh doanh",
            ai
        )

        self.last_result = ""
        self.main_container = tk.Frame(self.content, bg=COLORS["bg"])
        self.main_container.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

        self.setup_ui()

    # ==========================================================
    # UI
    # ==========================================================

    def setup_ui(self):
        self.clear_container()

        summary = self.safe_get_summary()

        self.build_kpi_cards(summary)
        self.build_control_bar()
        self.build_result_area()
        self.restore_cached_result()

    def clear_container(self):
        for widget in self.main_container.winfo_children():
            widget.destroy()

    def build_kpi_cards(self, summary):
        cards_frame = tk.Frame(self.main_container, bg=COLORS["bg"])
        cards_frame.pack(fill=tk.X, pady=(0, 12))

        cards = [
            (
                "TỔNG THIẾT BỊ",
                str(summary.get("total_devices", 0)),
                "📱",
                "#8b5cf6",
                "Số sản phẩm đang quản lý"
            ),
            (
                "TỒN KHO THẤP",
                str(summary.get("low_stock", 0)),
                "⚠️",
                "#ef4444",
                "Sản phẩm cần chú ý nhập thêm"
            ),
            (
                "DOANH THU",
                self.format_money(summary.get("revenue", 0)),
                "💰",
                "#10b981",
                "Tổng doanh thu đã ghi nhận"
            ),
            (
                "ĐƠN HÀNG",
                str(summary.get("orders", 0)),
                "📦",
                "#3b82f6",
                "Tổng số đơn hàng đã tạo"
            ),
        ]

        for title, value, icon, color, subtitle in cards:
            self.create_kpi_card(cards_frame, title, value, icon, color, subtitle)

    def create_kpi_card(self, parent, title, value, icon, color, subtitle):
        card = tk.Frame(
            parent,
            bg="#1a1b2e",
            padx=18,
            pady=18,
            highlightbackground="#2a2b3d",
            highlightthickness=1
        )
        card.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=8)

        header = tk.Frame(card, bg="#1a1b2e")
        header.pack(fill=tk.X)

        tk.Label(
            header,
            text=icon,
            fg=color,
            bg="#1a1b2e",
            font=("Segoe UI", 17)
        ).pack(side=tk.LEFT)

        tk.Label(
            header,
            text=f" {title}",
            fg="#a7abc3",
            bg="#1a1b2e",
            font=("Segoe UI", 9, "bold")
        ).pack(side=tk.LEFT, pady=(3, 0))

        tk.Label(
            card,
            text=value,
            fg="#ffffff",
            bg="#1a1b2e",
            font=("Segoe UI", 22, "bold")
        ).pack(anchor="w", pady=(10, 2))

        tk.Label(
            card,
            text=subtitle,
            fg="#6f7288",
            bg="#1a1b2e",
            font=("Segoe UI", 8)
        ).pack(anchor="w")

    def build_control_bar(self):
        control_frame = tk.Frame(
            self.main_container,
            bg="#15172a",
            padx=18,
            pady=12,
            highlightbackground="#2a2b3d",
            highlightthickness=1
        )
        control_frame.pack(fill=tk.X, pady=(0, 12), padx=8)

        left_control = tk.Frame(control_frame, bg="#15172a")
        left_control.pack(side=tk.LEFT, fill=tk.X, expand=True)

        tk.Label(
            left_control,
            text="✨ Phân tích dữ liệu chuyên sâu bằng OpenRouter AI",
            fg="#c4b5fd",
            bg="#15172a",
            font=("Segoe UI", 12, "bold")
        ).pack(anchor="w")

        tk.Label(
            left_control,
            text="AI dựa trên dữ liệu thật của MobileViet để nhận định doanh thu, tồn kho, bán chạy và chiến lược.",
            fg="#a7abc3",
            bg="#15172a",
            font=("Segoe UI", 9)
        ).pack(anchor="w", pady=(4, 0))

        right_control = tk.Frame(control_frame, bg="#15172a")
        right_control.pack(side=tk.RIGHT)

        self.fullscreen_btn = self.create_action_button(
            right_control,
            "🔍 Xem lớn",
            self.show_full_result,
            "#9333ea",
            "#7e22ce"
        )

        self.export_btn = self.create_action_button(
            right_control,
            "📄 Xuất báo cáo",
            self.export_report,
            "#374151",
            "#4b5563"
        )

        self.copy_btn = self.create_action_button(
            right_control,
            "📋 Sao chép",
            self.copy_result,
            "#2563eb",
            "#1d4ed8"
        )

        self.refresh_btn = self.create_action_button(
            right_control,
            "🔄 Làm mới",
            self.refresh_data,
            "#0f766e",
            "#115e59"
        )

        self.analyze_btn = self.create_action_button(
            right_control,
            "🚀 Bắt đầu phân tích",
            self.run_analysis,
            "#7c3aed",
            "#6d28d9",
            padx=14
        )

    def create_action_button(self, parent, text, command, bg, active_bg, padx=12):
        btn = tk.Button(
            parent,
            text=text,
            command=command,
            bg=bg,
            fg="#ffffff",
            activebackground=active_bg,
            activeforeground="#ffffff",
            relief=tk.FLAT,
            font=("Segoe UI", 9, "bold"),
            padx=padx,
            pady=7,
            cursor="hand2"
        )
        btn.pack(side=tk.LEFT, padx=(0, 8))
        return btn

    def build_result_area(self):
        result_frame = tk.Frame(
            self.main_container,
            bg="#1a1b2e",
            padx=18,
            pady=14,
            highlightbackground="#2a2b3d",
            highlightthickness=1
        )
        result_frame.pack(fill=tk.BOTH, expand=True, padx=8, pady=(0, 10))

        result_header = tk.Frame(result_frame, bg="#1a1b2e")
        result_header.pack(fill=tk.X, pady=(0, 8))

        tk.Label(
            result_header,
            text="🧠 AI Nhận định & Đề xuất chiến lược",
            fg="#ffffff",
            bg="#1a1b2e",
            font=("Segoe UI", 12, "bold")
        ).pack(side=tk.LEFT)

        self.status_label = tk.Label(
            result_header,
            text="Sẵn sàng phân tích",
            fg="#a7abc3",
            bg="#1a1b2e",
            font=("Segoe UI", 9)
        )
        self.status_label.pack(side=tk.RIGHT)

        self.progress = ttk.Progressbar(result_frame, mode="indeterminate")

        self.text_frame = tk.Frame(result_frame, bg="#0d0e18")
        self.text_frame.pack(fill=tk.BOTH, expand=True)

        scrollbar = ttk.Scrollbar(self.text_frame, orient="vertical")
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.result_text = tk.Text(
            self.text_frame,
            bg="#0d0e18",
            fg="#d8d7ff",
            insertbackground="#ffffff",
            relief=tk.FLAT,
            font=("Segoe UI", 10),
            padx=18,
            pady=18,
            wrap=tk.WORD,
            spacing1=5,
            spacing2=4,
            yscrollcommand=scrollbar.set
        )
        self.result_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        scrollbar.configure(command=self.result_text.yview)
        self.configure_text_tags(self.result_text, small=True)

        self.result_text.bind(
            "<MouseWheel>",
            lambda e: self.result_text.yview_scroll(int(-1 * (e.delta / 120)), "units")
        )

    def configure_text_tags(self, widget, small=False):
        if small:
            sizes = {
                "title": 12,
                "section": 10,
                "normal": 10,
            }
            normal_color = "#d8d7ff"
        else:
            sizes = {
                "title": 15,
                "section": 12,
                "normal": 12,
            }
            normal_color = "#ffffff"

        widget.tag_configure(
            "title",
            foreground="#c4b5fd",
            font=("Segoe UI", sizes["title"], "bold")
        )
        widget.tag_configure(
            "section",
            foreground="#93c5fd",
            font=("Segoe UI", sizes["section"], "bold")
        )
        widget.tag_configure(
            "good",
            foreground="#10b981",
            font=("Segoe UI", sizes["normal"], "bold")
        )
        widget.tag_configure(
            "warn",
            foreground="#f59e0b",
            font=("Segoe UI", sizes["normal"], "bold")
        )
        widget.tag_configure(
            "danger",
            foreground="#ef4444",
            font=("Segoe UI", sizes["normal"], "bold")
        )
        widget.tag_configure(
            "normal",
            foreground=normal_color,
            font=("Segoe UI", sizes["normal"])
        )

    def restore_cached_result(self):
        cached = ""

        if self.ai and hasattr(self.ai, "last_analysis_cache"):
            cached = self.ai.last_analysis_cache or ""

        if cached:
            self.last_result = cached
            self.insert_result_text(cached)
            return

        default_text = (
            "🤖 OPENROUTER AI SẴN SÀNG PHÂN TÍCH MOBILEVIET\n\n"
            "Bấm “Bắt đầu phân tích” để AI tổng hợp dữ liệu cửa hàng và đưa ra nhận định chuyên sâu.\n\n"
            "API Key(1)  sk-or-v1-d069208eafb5e27bb3e28c71da0 \n\n"
            "API Key(2)  d6ac084d9d3106d055470bdffa72a3b4d0125 \n\n"
            "API Key để test chức năng = (1)+(2) \n\n"
            "AI sẽ phân tích các nhóm dữ liệu:\n"
            "• Doanh thu và số lượng đơn hàng\n"
            "• Sản phẩm bán chạy\n"
            "• Sản phẩm tồn kho thấp\n"
            "• Rủi ro kinh doanh\n"
            "• Gợi ý nhập hàng và chiến lược bán hàng\n\n"
            "Lưu ý: AI chỉ dùng để hỗ trợ ra quyết định, dữ liệu thực tế vẫn lấy từ hệ thống MobileViet."
        )

        self.last_result = default_text
        self.insert_result_text(default_text)

    # ==========================================================
    # DATA
    # ==========================================================

    def safe_get_summary(self):
        try:
            return self.db.analytics_summary()
        except Exception:
            return {
                "total_devices": 0,
                "low_stock": 0,
                "revenue": 0,
                "orders": 0
            }

    def safe_get_best_sellers(self):
        try:
            return self.db.best_sellers()
        except Exception:
            return []

    def safe_get_low_stock(self):
        try:
            return self.db.low_stock_devices()
        except Exception:
            return []

    def build_ai_prompt(self, summary, best_sellers, low_stock):
        best_seller_text = self.format_best_sellers(best_sellers)
        low_stock_text = self.format_low_stock(low_stock)

        return f"""
Bạn là chuyên gia phân tích kinh doanh bán lẻ điện thoại cho cửa hàng MobileViet.
Bạn đang phân tích dữ liệu thật từ phần mềm quản lý cửa hàng.

QUY TẮC BẮT BUỘC:
- Chỉ xuất báo cáo cuối cùng.
- Không viết quá trình suy nghĩ.
- Không viết tiếng Anh.
- Không dùng bảng Markdown.
- Không dùng HTML.
- Không dùng ký tự **.
- Không nói "tôi đang phân tích" hoặc "let me analyze".
- Chỉ phân tích liên quan đến MobileViet: thiết bị di động, phụ kiện, tồn kho, bán hàng, trả góp, bảo hành và doanh thu.

DỮ LIỆU TỔNG QUAN:
- Tổng thiết bị trong hệ thống: {summary.get('total_devices', 0)}
- Số sản phẩm tồn kho thấp: {summary.get('low_stock', 0)}
- Doanh thu hiện tại: {summary.get('revenue', 0)} VND
- Tổng số đơn hàng: {summary.get('orders', 0)}

TOP SẢN PHẨM BÁN CHẠY:
{best_seller_text}

SẢN PHẨM TỒN KHO THẤP:
{low_stock_text}

Hãy trả lời bằng tiếng Việt, chuyên nghiệp, dễ hiểu, theo đúng cấu trúc:

I. TÓM TẮT TỔNG QUAN
- Nhận xét ngắn về tình hình hiện tại.

II. ĐIỂM TỐT
- Nêu 2 đến 3 điểm tích cực.

III. RỦI RO CẦN CHÚ Ý
- Nêu 2 đến 3 rủi ro nếu có.

IV. GỢI Ý NHẬP HÀNG
- Gợi ý sản phẩm hoặc nhóm sản phẩm nên ưu tiên nhập.

V. CHIẾN LƯỢC BÁN HÀNG
- Đưa ra 3 đến 4 hành động cụ thể để tăng doanh thu.

VI. KẾT LUẬN
- Chốt lại bằng nhận định ngắn gọn.
"""

    def format_best_sellers(self, best_sellers):
        if not best_sellers:
            return "Chưa có dữ liệu"

        return "\n".join([
            f"- {item[0]}: đã bán {item[1]}"
            for item in best_sellers[:8]
        ])

    def format_low_stock(self, low_stock):
        if not low_stock:
            return "Không có sản phẩm tồn kho thấp"

        return "\n".join([
            f"- {item[0]}: tồn kho {item[1]}"
            for item in low_stock[:8]
        ])

    # ==========================================================
    # ACTIONS
    # ==========================================================

    def run_analysis(self):
        if not self.ai or not getattr(self.ai, "client", None):
            messagebox.showwarning(
                "Thiếu API Key",
                "Vui lòng bấm nút '🔑 API Key' ở góc trên bên phải để kích hoạt OpenRouter AI trước khi sử dụng."
            )
            return

        summary_data = self.safe_get_summary()
        best_sellers_data = self.safe_get_best_sellers()
        low_stock_data = self.safe_get_low_stock()

        self.set_loading(True)
        self.show_loading_text()

        threading.Thread(
            target=self.process_ai,
            args=(summary_data, best_sellers_data, low_stock_data),
            daemon=True
        ).start()

    def show_loading_text(self):
        loading_text = (
            "⏳ OpenRouter AI đang phân tích dữ liệu MobileViet...\n\n"
            "• Đang tổng hợp doanh thu\n"
            "• Đang kiểm tra tồn kho thấp\n"
            "• Đang phân tích sản phẩm bán chạy\n"
            "• Đang tạo đề xuất chiến lược kinh doanh\n\n"
            "Vui lòng chờ trong giây lát..."
        )

        self.result_text.configure(state=tk.NORMAL)
        self.result_text.delete(1.0, tk.END)
        self.result_text.insert(tk.END, loading_text)
        self.result_text.configure(state=tk.DISABLED)

    def process_ai(self, summary, best_sellers, low_stock):
        try:
            prompt = self.build_ai_prompt(summary, best_sellers, low_stock)
            result = self.ai.generate(prompt)
            clean_result = self.clean_ai_text(result)

            if self.ai:
                self.ai.last_analysis_cache = clean_result

            self.main_container.after(0, self.update_ui_result, clean_result)

        except Exception as e:
            error_msg = (
                f"❌ Lỗi khi kết nối OpenRouter AI: {e}\n\n"
                "Gợi ý kiểm tra:\n"
                "• Máy tính có mạng hay chưa\n"
                "• API Key OpenRouter có đúng không\n"
                "• Tài khoản OpenRouter còn quota không\n"
                "• Model OpenRouter đang dùng có hoạt động không"
            )
            self.main_container.after(0, self.update_ui_result, error_msg)

    def update_ui_result(self, text):
        self.set_loading(False)
        self.last_result = text
        self.insert_result_text(text)

    def set_loading(self, loading):
        if loading:
            self.analyze_btn.configure(state=tk.DISABLED, text="⏳ Đang phân tích...")
            self.refresh_btn.configure(state=tk.DISABLED)
            self.export_btn.configure(state=tk.DISABLED)
            self.copy_btn.configure(state=tk.DISABLED)
            self.fullscreen_btn.configure(state=tk.DISABLED)
            self.status_label.configure(text="OpenRouter AI đang xử lý dữ liệu...")
            self.progress.pack(fill=tk.X, pady=(0, 12), before=self.text_frame)
            self.progress.start(15)
            return

        self.progress.stop()
        self.progress.pack_forget()
        self.analyze_btn.configure(state=tk.NORMAL, text="🚀 Phân tích lại")
        self.refresh_btn.configure(state=tk.NORMAL)
        self.export_btn.configure(state=tk.NORMAL)
        self.copy_btn.configure(state=tk.NORMAL)
        self.fullscreen_btn.configure(state=tk.NORMAL)
        self.status_label.configure(text="Phân tích hoàn tất")

    def clean_ai_text(self, text):
        if text is None:
            return "Không nhận được phản hồi từ OpenRouter AI."

        text = str(text)
        text = text.replace("**", "")
        text = text.replace("##", "")
        text = text.replace("<br>", "\n")
        text = text.replace("\r\n", "\n")
        text = text.strip()

        bad_starts = [
            "okay, let me",
            "let me analyze",
            "looking at the data",
            "i need to",
            "we need to",
            "first,",
        ]

        cleaned_lines = []

        for line in text.splitlines():
            raw = line.strip()
            lower = raw.lower()

            if not raw:
                cleaned_lines.append("")
                continue

            if any(lower.startswith(bad) for bad in bad_starts):
                continue

            cleaned_lines.append(line)

        cleaned_text = "\n".join(cleaned_lines).strip()

        if not cleaned_text:
            return "OpenRouter AI đã phản hồi nhưng nội dung không hợp lệ. Vui lòng bấm Phân tích lại."

        return cleaned_text

    # ==========================================================
    # RESULT TEXT
    # ==========================================================

    def insert_result_text(self, text):
        self.result_text.configure(state=tk.NORMAL)
        self.result_text.delete(1.0, tk.END)
        self.insert_text_with_tags(self.result_text, text)
        self.result_text.configure(state=tk.DISABLED)

    def insert_text_with_tags(self, widget, text):
        for line in str(text).splitlines():
            clean = line.strip()

            if not clean:
                widget.insert(tk.END, "\n")
                continue

            tag = self.get_line_tag(clean)
            prefix = "\n" if tag == "section" else ""
            widget.insert(tk.END, f"{prefix}{clean}\n", tag)

    def get_line_tag(self, line):
        upper = line.upper()

        if upper.startswith("🤖") or "OPENROUTER" in upper:
            return "title"

        if upper.startswith(("I.", "II.", "III.", "IV.", "V.", "VI.")):
            return "section"

        if any(word in upper for word in ["RỦI RO", "CẢNH BÁO", "CẦN CHÚ Ý"]):
            return "danger"

        if any(word in upper for word in ["ĐIỂM TỐT", "TỐT", "ỔN ĐỊNH"]):
            return "good"

        if any(word in upper for word in ["GỢI Ý", "CHIẾN LƯỢC", "ĐỀ XUẤT"]):
            return "warn"

        return "normal"

    # ==========================================================
    # POPUP / COPY / EXPORT
    # ==========================================================

    def show_full_result(self):
        text = self.last_result.strip()

        if not text:
            messagebox.showwarning("Chú ý", "Chưa có nội dung phân tích để xem.")
            return

        top = tk.Toplevel(self.winfo_toplevel())
        top.title("Báo cáo AI phân tích kinh doanh MobileViet")
        top.geometry("1050x740")
        top.configure(bg="#0d0e18")
        top.transient(self.winfo_toplevel())

        header = tk.Frame(top, bg="#15172a", padx=20, pady=14)
        header.pack(fill=tk.X)

        tk.Label(
            header,
            text="🤖 BÁO CÁO AI PHÂN TÍCH KINH DOANH MOBILEVIET",
            bg="#15172a",
            fg="#c4b5fd",
            font=("Segoe UI", 15, "bold")
        ).pack(side=tk.LEFT)

        tk.Button(
            header,
            text="Đóng",
            command=top.destroy,
            bg="#ef4444",
            fg="white",
            bd=0,
            padx=14,
            pady=6,
            font=("Segoe UI", 9, "bold"),
            cursor="hand2"
        ).pack(side=tk.RIGHT)

        body = tk.Frame(top, bg="#0d0e18", padx=20, pady=20)
        body.pack(fill=tk.BOTH, expand=True)

        text_frame = tk.Frame(body, bg="#111322")
        text_frame.pack(fill=tk.BOTH, expand=True)

        scrollbar = ttk.Scrollbar(text_frame, orient="vertical")
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        detail_text = tk.Text(
            text_frame,
            bg="#111322",
            fg="#ffffff",
            insertbackground="#ffffff",
            relief=tk.FLAT,
            font=("Segoe UI", 12),
            padx=22,
            pady=22,
            wrap=tk.WORD,
            spacing1=6,
            spacing2=5,
            yscrollcommand=scrollbar.set
        )
        detail_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        scrollbar.configure(command=detail_text.yview)
        self.configure_text_tags(detail_text, small=False)

        detail_text.configure(state=tk.NORMAL)
        self.insert_text_with_tags(detail_text, text)
        detail_text.configure(state=tk.DISABLED)

        detail_text.bind(
            "<MouseWheel>",
            lambda e: detail_text.yview_scroll(int(-1 * (e.delta / 120)), "units")
        )

    def refresh_data(self):
        cached = self.last_result
        self.setup_ui()

        if cached:
            self.last_result = cached
            self.insert_result_text(cached)

    def copy_result(self):
        text = self.last_result.strip()

        if not text:
            messagebox.showwarning("Chú ý", "Chưa có nội dung phân tích để sao chép.")
            return

        try:
            self.winfo_toplevel().clipboard_clear()
            self.winfo_toplevel().clipboard_append(text)
            messagebox.showinfo("Thành công", "Đã sao chép nội dung phân tích AI.")
        except Exception as e:
            messagebox.showerror("Lỗi", f"Không thể sao chép nội dung: {e}")

    def export_report(self):
        text = self.last_result.strip()

        if not text:
            messagebox.showwarning("Chú ý", "Chưa có nội dung phân tích để xuất báo cáo.")
            return

        now = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")

        file_path = filedialog.asksaveasfilename(
            title="Lưu báo cáo AI",
            defaultextension=".txt",
            initialfile=f"bao_cao_ai_mobileviet_{now}.txt",
            filetypes=[
                ("Text files", "*.txt"),
                ("All files", "*.*")
            ]
        )

        if not file_path:
            return

        try:
            content = self.build_export_content(text)

            with open(file_path, "w", encoding="utf-8") as file:
                file.write(content)

            messagebox.showinfo(
                "Thành công",
                f"Đã xuất báo cáo AI thành công!\n\n{file_path}"
            )

        except Exception as e:
            messagebox.showerror("Lỗi", f"Không thể xuất báo cáo AI: {e}")

    def build_export_content(self, text):
        summary = self.safe_get_summary()

        return (
            "BÁO CÁO AI PHÂN TÍCH KINH DOANH MOBILEVIET\n"
            f"Thời gian xuất: {datetime.datetime.now().strftime('%d/%m/%Y %H:%M:%S')}\n"
            "Nguồn AI: OpenRouter\n"
            "\n"
            "==================== KPI TỔNG QUAN ====================\n"
            f"Tổng thiết bị: {summary.get('total_devices', 0)}\n"
            f"Tồn kho thấp: {summary.get('low_stock', 0)}\n"
            f"Doanh thu: {self.format_money(summary.get('revenue', 0))}\n"
            f"Tổng đơn hàng: {summary.get('orders', 0)}\n"
            "\n"
            "==================== NỘI DUNG PHÂN TÍCH AI ====================\n"
            f"{text}\n"
        )

    # ==========================================================
    # HELPERS
    # ==========================================================

    def format_money(self, value):
        try:
            return f"{float(value):,.0f}đ".replace(",", ".")
        except Exception:
            return "0đ"