import tkinter as tk
from tkinter import ttk, messagebox
from ui.base_view import BaseView
from ui.theme import COLORS
import threading

class AnalyticsView(BaseView):
    def __init__(self, parent, db, ai=None):
        super().__init__(parent, db, "🤖 AI Phân tích kinh doanh", "Hệ thống AI phân tích dữ liệu, gợi ý nhập hàng và dự báo doanh thu", ai)
        
        self.main_container = tk.Frame(self.content, bg=COLORS["bg"])
        self.main_container.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

        self.setup_ui()

    def setup_ui(self):
        summary = self.db.analytics_summary()
        cards_frame = tk.Frame(self.main_container, bg=COLORS["bg"])
        cards_frame.pack(fill=tk.X, pady=(0, 20))

        def create_card(parent, title, value, icon, color):
            card = tk.Frame(parent, bg="#1a1b2e", padx=20, pady=20)
            card.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=8)
            
            header = tk.Frame(card, bg="#1a1b2e")
            header.pack(fill=tk.X)
            tk.Label(header, text=icon, fg=color, bg="#1a1b2e", font=("Segoe UI", 16)).pack(side=tk.LEFT)
            tk.Label(header, text=f" {title}", fg="#a7abc3", bg="#1a1b2e", font=("Segoe UI", 10, "bold")).pack(side=tk.LEFT, pady=(3,0))
            
            tk.Label(card, text=value, fg="#ffffff", bg="#1a1b2e", font=("Segoe UI", 24, "bold")).pack(anchor="w", pady=(10, 0))

        create_card(cards_frame, "TỔNG THIẾT BỊ", str(summary['total_devices']), "📱", "#8b5cf6")
        create_card(cards_frame, "TỒN KHO THẤP", str(summary['low_stock']), "⚠️", "#ef4444")
        create_card(cards_frame, "DOANH THU", f"{summary['revenue']:,.0f}đ", "💰", "#10b981")
        create_card(cards_frame, "ĐƠN HÀNG", str(summary['orders']), "📦", "#3b82f6")

        control_frame = tk.Frame(self.main_container, bg="#15172a", padx=20, pady=15)
        control_frame.pack(fill=tk.X, pady=(0, 20), padx=8)
        
        tk.Label(control_frame, text="✨ Phân tích dữ liệu chuyên sâu bằng Gemini AI", fg="#c4b5fd", bg="#15172a", font=("Segoe UI", 12, "bold")).pack(side=tk.LEFT)
        
        self.analyze_btn = tk.Button(
            control_frame, text="🚀 Bắt đầu phân tích", command=self.run_analysis, 
            bg="#7c3aed", fg="#ffffff", activebackground="#6d28d9", activeforeground="#ffffff", 
            relief=tk.FLAT, font=("Segoe UI", 10, "bold"), padx=20, pady=8, cursor="hand2"
        )
        self.analyze_btn.pack(side=tk.RIGHT)

        result_frame = tk.Frame(self.main_container, bg="#1a1b2e", padx=20, pady=20)
        result_frame.pack(fill=tk.BOTH, expand=True, padx=8, pady=(0, 10))

        tk.Label(result_frame, text="🧠 AI Nhận định & Đề xuất chiến lược", fg="#ffffff", bg="#1a1b2e", font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(0, 10))

        self.progress = ttk.Progressbar(result_frame, mode="indeterminate")
        
        self.text_frame = tk.Frame(result_frame, bg="#0d0e18")
        self.text_frame.pack(fill=tk.BOTH, expand=True)

        scrollbar = ttk.Scrollbar(self.text_frame, orient="vertical")
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.result_text = tk.Text(
            self.text_frame, bg="#0d0e18", fg="#d8d7ff", insertbackground="#ffffff", 
            relief=tk.FLAT, font=("Segoe UI", 11), padx=20, pady=20, wrap=tk.WORD, spacing1=6, spacing2=6,
            yscrollcommand=scrollbar.set
        )
        self.result_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.configure(command=self.result_text.yview)

        self.result_text.bind("<MouseWheel>", lambda e: self.result_text.yview_scroll(int(-1*(e.delta/120)), "units"))

        # --- ĐÃ THÊM: KHÔI PHỤC LỊCH SỬ TỪ BỘ NHỚ TẠM ---
        if self.ai and hasattr(self.ai, 'last_analysis_cache') and self.ai.last_analysis_cache:
            self.result_text.insert(tk.END, self.ai.last_analysis_cache)
        else:
            self.result_text.insert(tk.END, "Vui lòng bấm 'Bắt đầu phân tích' để AI tổng hợp dữ liệu cửa hàng và đưa ra lời khuyên chiến lược kinh doanh...")
        
        self.result_text.configure(state=tk.DISABLED)

    def run_analysis(self):
        if not self.ai or not self.ai.client:
            messagebox.showwarning("Thiếu API Key", "Vui lòng bấm nút '🔑 API Key' ở góc trên bên phải màn hình để kích hoạt AI trước khi sử dụng.")
            return

        try:
            summary_data = self.db.analytics_summary()
            best_sellers_data = self.db.best_sellers()
            low_stock_data = self.db.low_stock_devices()
        except Exception as e:
            messagebox.showerror("Lỗi CSDL", f"Không thể lấy dữ liệu: {e}")
            return

        self.analyze_btn.configure(state=tk.DISABLED, text="⏳ Đang suy nghĩ...")
        self.progress.pack(fill=tk.X, pady=(0, 15), before=self.text_frame)
        self.progress.start(15)
        
        self.result_text.configure(state=tk.NORMAL)
        self.result_text.delete(1.0, tk.END)
        self.result_text.insert(tk.END, "Đang trích xuất dữ liệu bán hàng...\nĐang gửi dữ liệu đến AI để phân tích...")
        self.result_text.configure(state=tk.DISABLED)

        threading.Thread(target=self._process_ai, args=(summary_data, best_sellers_data, low_stock_data), daemon=True).start()

    def _process_ai(self, summary, best_sellers, low_stock):
        try:
            prompt = f"""
            Đóng vai là một chuyên gia phân tích kinh doanh bán lẻ điện thoại. Hãy phân tích ngắn gọn dữ liệu sau của cửa hàng MobileViet và đưa ra 3-4 gạch đầu dòng đề xuất chiến lược:
            - Doanh thu hiện tại: {summary['revenue']} VND
            - Số máy tồn kho thấp: {summary['low_stock']}
            - Top sản phẩm bán chạy: {', '.join([item[0] for item in best_sellers]) if best_sellers else 'Chưa có dữ liệu'}
            - Sản phẩm sắp hết hàng cần nhập: {', '.join([item[0] for item in low_stock]) if low_stock else 'Không có'}
            
            Yêu cầu: Viết tiếng Việt, giọng điệu chuyên nghiệp, trình bày rõ ràng bằng các gạch đầu dòng ngắn gọn.
            (Lưu ý hệ thống: TUYỆT ĐỐI KHÔNG dùng bảng biểu Markdown, KHÔNG dùng thẻ HTML, KHÔNG dùng ký tự in đậm **).
            """
            
            result = self.ai.generate(prompt)
            clean_result = result.replace("**", "").replace("##", "").replace("<br>", "\n")
            
            # --- ĐÃ THÊM: LƯU KẾT QUẢ VÀO BỘ NHỚ TẠM CỦA ĐỐI TƯỢNG AI ---
            if self.ai:
                self.ai.last_analysis_cache = clean_result

            self.main_container.after(0, self._update_ui_result, clean_result)
        except Exception as e:
            error_msg = f"❌ Lỗi khi kết nối AI: {e}\n\n(Lưu ý: Hãy chắc chắn máy tính có mạng và API Key hợp lệ)"
            self.main_container.after(0, self._update_ui_result, error_msg)

    def _update_ui_result(self, text):
        self.progress.stop()
        self.progress.pack_forget()
        self.analyze_btn.configure(state=tk.NORMAL, text="🚀 Phân tích lại")
        
        self.result_text.configure(state=tk.NORMAL)
        self.result_text.delete(1.0, tk.END)
        self.result_text.insert(tk.END, text)
        self.result_text.configure(state=tk.DISABLED)