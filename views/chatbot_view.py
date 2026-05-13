import tkinter as tk
from tkinter import ttk
from datetime import datetime
from ui.base_view import BaseView
from ui.theme import COLORS

class ChatbotView(BaseView):
    def __init__(self, parent, db, ai=None):
        super().__init__(parent, db, "🤖 Trợ lý tư vấn MobileViet AI", "Tư vấn điện thoại, phụ kiện, trả góp, bảo hành — miễn phí, ổn định", ai)
        
        # Khởi tạo bộ nhớ lịch sử chat nếu chưa có
        if self.ai and not hasattr(self.ai, 'chat_history'):
            self.ai.chat_history = []

        container = tk.Frame(self.content, bg=COLORS["bg"])
        container.pack(fill=tk.BOTH, expand=True)

        # 1. KHU VỰC NHẬP TIN NHẮN (Pack side=BOTTOM để nó luôn nằm dưới cùng)
        input_frame = tk.Frame(container, bg="#1a1b2e", padx=20, pady=15)
        input_frame.pack(side=tk.BOTTOM, fill=tk.X)

        self.chat_entry = tk.Entry(
            input_frame, bg="#0d0e18", fg="#ffffff", insertbackground="#ffffff",
            relief=tk.FLAT, font=("Segoe UI", 11)
        )
        self.chat_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=10, padx=(0, 10))
        self.chat_entry.bind("<Return>", lambda e: self.send_chat_message())

        tk.Button(
            input_frame, text="🚀 Gửi", command=self.send_chat_message,
            bg=COLORS["purple"], fg="#ffffff", relief=tk.FLAT, 
            font=("Segoe UI", 10, "bold"), padx=20, cursor="hand2"
        ).pack(side=tk.RIGHT)

        # 2. KHU VỰC HIỂN THỊ TIN NHẮN (Dùng Frame trung gian để chứa Canvas)
        display_frame = tk.Frame(container, bg=COLORS["bg"])
        display_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        self.chat_canvas = tk.Canvas(display_frame, bg=COLORS["bg"], highlightthickness=0)
        self.chat_frame = tk.Frame(self.chat_canvas, bg=COLORS["bg"])
        
        scrollbar = ttk.Scrollbar(display_frame, orient="vertical", command=self.chat_canvas.yview)
        self.chat_canvas.configure(yscrollcommand=scrollbar.set)

        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.chat_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        self.chat_canvas_window = self.chat_canvas.create_window((0, 0), window=self.chat_frame, anchor="nw")

        # Đồng bộ độ rộng và vùng cuộn
        self.chat_frame.bind("<Configure>", lambda e: self.chat_canvas.configure(scrollregion=self.chat_canvas.bbox("all")))
        self.chat_canvas.bind("<Configure>", lambda e: self.chat_canvas.itemconfig(self.chat_canvas_window, width=e.width))

        # Fix cuộn chuột
        self.chat_canvas.bind('<Enter>', lambda e: self.chat_canvas.bind_all("<MouseWheel>", self._on_mousewheel))
        self.chat_canvas.bind('<Leave>', lambda e: self.chat_canvas.unbind_all("<MouseWheel>"))

        # Hiển thị lại lịch sử hoặc câu chào mặc định nếu mới bắt đầu
        if self.ai and self.ai.chat_history:
            self.load_history()
        else:
            self.add_bot_message("✅ MobileViet AI sẵn sàng! Bạn có thể hỏi: iPhone nào tốt, máy dưới 10 triệu, Samsung chơi game, phụ kiện sạc nhanh...", save=False)

    def _on_mousewheel(self, event):
        self.chat_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def load_history(self):
        if self.ai and hasattr(self.ai, 'chat_history'):
            for msg in self.ai.chat_history:
                if msg["role"] == "user": self._render_user_bubble(msg["text"], msg["time"])
                else: self._render_bot_bubble(msg["text"], msg["time"])
        self.scroll_chat_bottom()

    def scroll_chat_bottom(self):
        self.chat_canvas.update_idletasks()
        self.chat_canvas.yview_moveto(1.0)

    def send_chat_message(self):
        text = self.chat_entry.get().strip()
        if not text: return
        self.chat_entry.delete(0, tk.END)
        self.add_user_message(text)
        if self.ai:
            reply = self.ai.generate(text + "\n(Trả lời ngắn gọn, không bảng biểu, không ký tự **)")
            self.add_bot_message(reply.replace("**", "").replace("|", ""))

    def add_user_message(self, text):
        time_str = datetime.now().strftime("%H:%M")
        self._render_user_bubble(text, time_str)
        if self.ai: self.ai.chat_history.append({"role": "user", "text": text, "time": time_str})
        self.scroll_chat_bottom()

    def add_bot_message(self, text, save=True):
        time_str = datetime.now().strftime("%H:%M")
        self._render_bot_bubble(text, time_str)
        if save and self.ai: 
            self.ai.chat_history.append({"role": "bot", "text": text, "time": time_str})
        self.scroll_chat_bottom()

    def _render_user_bubble(self, text, time_str):
        outer = tk.Frame(self.chat_frame, bg=COLORS["bg"])
        outer.pack(fill=tk.X, pady=4, padx=16)
        wrapper = tk.Frame(outer, bg=COLORS["bg"])
        wrapper.pack(side=tk.RIGHT)
        bubble = tk.Label(wrapper, text=text, bg=COLORS["purple"], fg="#ffffff", justify="left", wraplength=350, padx=12, pady=8, font=("Segoe UI", 10))
        bubble.pack(anchor="e")
        tk.Label(wrapper, text=time_str, bg=COLORS["bg"], fg="#6f7288", font=("Segoe UI", 7)).pack(anchor="e")

    def _render_bot_bubble(self, text, time_str):
        outer = tk.Frame(self.chat_frame, bg=COLORS["bg"])
        outer.pack(fill=tk.X, pady=4, padx=16)
        wrapper = tk.Frame(outer, bg=COLORS["bg"])
        wrapper.pack(side=tk.LEFT)
        bubble_f = tk.Frame(wrapper, bg="#1b1f39", padx=12, pady=8)
        bubble_f.pack(anchor="w")
        tk.Label(bubble_f, text="🤖 MobileViet AI", bg="#1b1f39", fg="#c4b5fd", font=("Segoe UI", 8, "bold")).pack(anchor="w")
        tk.Label(bubble_f, text=text, bg="#1b1f39", fg="#ffffff", justify="left", wraplength=400, font=("Segoe UI", 10)).pack(anchor="w", pady=(2, 0))
        tk.Label(wrapper, text=time_str, bg=COLORS["bg"], fg="#6f7288", font=("Segoe UI", 7)).pack(anchor="w")