import tkinter as tk
from tkinter import ttk
from datetime import datetime

from ui.base_view import BaseView
from ui.theme import COLORS


class ChatbotView(BaseView):
    MAX_HISTORY = 60

    def __init__(self, parent, db, ai=None):
        super().__init__(
            parent,
            db,
            "🤖 Trợ lý tư vấn MobileViet AI",
            "Chỉ tư vấn điện thoại, phụ kiện, trả góp, bảo hành và sản phẩm MobileViet",
            ai
        )

        self.init_chat_history()

        self.container = tk.Frame(self.content, bg=COLORS["bg"])
        self.container.pack(fill=tk.BOTH, expand=True)

        self.build_input_area()
        self.build_chat_area()
        self.show_initial_messages()

    # ==========================================================
    # UI
    # ==========================================================

    def init_chat_history(self):
        if self.ai and not hasattr(self.ai, "chat_history"):
            self.ai.chat_history = []

    def build_input_area(self):
        input_frame = tk.Frame(
            self.container,
            bg="#1a1b2e",
            padx=20,
            pady=15
        )
        input_frame.pack(side=tk.BOTTOM, fill=tk.X)

        self.chat_entry = tk.Entry(
            input_frame,
            bg="#0d0e18",
            fg="#ffffff",
            insertbackground="#ffffff",
            relief=tk.FLAT,
            font=("Segoe UI", 11)
        )
        self.chat_entry.pack(
            side=tk.LEFT,
            fill=tk.X,
            expand=True,
            ipady=10,
            padx=(0, 10)
        )
        self.chat_entry.bind("<Return>", lambda e: self.send_chat_message())
        self.chat_entry.focus_set()

        tk.Button(
            input_frame,
            text="🚀 Gửi",
            command=self.send_chat_message,
            bg=COLORS["purple"],
            fg="#ffffff",
            relief=tk.FLAT,
            font=("Segoe UI", 10, "bold"),
            padx=20,
            cursor="hand2"
        ).pack(side=tk.RIGHT)

    def build_chat_area(self):
        display_frame = tk.Frame(self.container, bg=COLORS["bg"])
        display_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        self.chat_canvas = tk.Canvas(
            display_frame,
            bg=COLORS["bg"],
            highlightthickness=0
        )

        self.chat_frame = tk.Frame(self.chat_canvas, bg=COLORS["bg"])

        scrollbar = ttk.Scrollbar(
            display_frame,
            orient="vertical",
            command=self.chat_canvas.yview
        )

        self.chat_canvas.configure(yscrollcommand=scrollbar.set)

        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.chat_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.chat_canvas_window = self.chat_canvas.create_window(
            (0, 0),
            window=self.chat_frame,
            anchor="nw"
        )

        self.chat_frame.bind(
            "<Configure>",
            lambda e: self.chat_canvas.configure(
                scrollregion=self.chat_canvas.bbox("all")
            )
        )

        self.chat_canvas.bind(
            "<Configure>",
            lambda e: self.chat_canvas.itemconfig(
                self.chat_canvas_window,
                width=e.width
            )
        )

        self.chat_canvas.bind(
            "<Enter>",
            lambda e: self.chat_canvas.bind_all("<MouseWheel>", self.on_mousewheel)
        )
        self.chat_canvas.bind(
            "<Leave>",
            lambda e: self.chat_canvas.unbind_all("<MouseWheel>")
        )

    def show_initial_messages(self):
        if self.ai and getattr(self.ai, "chat_history", None):
            self.load_history()
            return

        self.add_bot_message(
            "✅ MobileViet AI sẵn sàng! Mình chỉ hỗ trợ các nội dung liên quan đến MobileViet như: tư vấn điện thoại, phụ kiện, trả góp, bảo hành, đơn hàng và sản phẩm trong cửa hàng.",
            save=False
        )

    # ==========================================================
    # CHAT LOGIC
    # ==========================================================

    def send_chat_message(self):
        text = self.chat_entry.get().strip()

        if not text:
            return

        self.chat_entry.delete(0, tk.END)
        self.add_user_message(text)

        if not self.ai:
            self.add_bot_message("Vui lòng cấu hình AI trước khi sử dụng chatbot.")
            return

        try:
            prompt = self.build_mobileviet_prompt(text)
            reply = self.ai.generate(prompt)
            reply = self.clean_ai_reply(reply)

        except Exception as e:
            reply = (
                "Mình chưa thể kết nối AI lúc này.\n"
                f"Chi tiết lỗi: {e}\n\n"
                "Bạn kiểm tra lại API Key OpenRouter hoặc kết nối mạng nhé."
            )

        self.add_bot_message(reply)

    def build_mobileviet_prompt(self, text):
        return f"""
Bạn là trợ lý tư vấn của cửa hàng MobileViet.

QUY TẮC BẮT BUỘC:
- Chỉ trả lời các câu hỏi liên quan đến MobileViet.
- Chủ đề được phép trả lời:
  điện thoại, máy tính bảng, laptop, phụ kiện, đồng hồ thông minh,
  tư vấn mua sản phẩm, so sánh sản phẩm, cấu hình, giá bán,
  trả góp, bảo hành, đơn hàng, tồn kho, chăm sóc khách hàng.
- Nếu người dùng hỏi ngoài chủ đề như thời tiết, học tập, nấu ăn, chính trị,
  chuyện cá nhân, giải trí không liên quan cửa hàng, hãy từ chối nhẹ nhàng.
- Khi từ chối, trả lời ngắn gọn và gợi ý người dùng hỏi lại về sản phẩm hoặc dịch vụ MobileViet.
- Không dùng bảng biểu.
- Không dùng ký tự **.
- Trả lời bằng tiếng Việt, ngắn gọn, dễ hiểu.

Câu hỏi của khách:
{text}
"""

    def clean_ai_reply(self, reply):
        if reply is None:
            return "AI không trả về nội dung. Bạn thử hỏi lại nhé."

        reply = str(reply)
        reply = reply.replace("**", "")
        reply = reply.replace("|", "")
        reply = reply.replace("<br>", "\n")
        reply = reply.strip()

        if not reply:
            return "AI chưa có phản hồi phù hợp. Bạn thử hỏi lại về sản phẩm MobileViet nhé."

        return reply

    # ==========================================================
    # HISTORY
    # ==========================================================

    def load_history(self):
        if not self.ai or not hasattr(self.ai, "chat_history"):
            return

        for message in self.ai.chat_history[-self.MAX_HISTORY:]:
            role = message.get("role")
            text = message.get("text", "")
            time_str = message.get("time", "")

            if role == "user":
                self.render_user_bubble(text, time_str)
            else:
                self.render_bot_bubble(text, time_str)

        self.scroll_chat_bottom()

    def save_message(self, role, text, time_str):
        if not self.ai:
            return

        if not hasattr(self.ai, "chat_history"):
            self.ai.chat_history = []

        self.ai.chat_history.append(
            {
                "role": role,
                "text": text,
                "time": time_str
            }
        )

        if len(self.ai.chat_history) > self.MAX_HISTORY:
            self.ai.chat_history = self.ai.chat_history[-self.MAX_HISTORY:]

    def add_user_message(self, text):
        time_str = datetime.now().strftime("%H:%M")
        self.render_user_bubble(text, time_str)
        self.save_message("user", text, time_str)
        self.scroll_chat_bottom()

    def add_bot_message(self, text, save=True):
        time_str = datetime.now().strftime("%H:%M")
        self.render_bot_bubble(text, time_str)

        if save:
            self.save_message("bot", text, time_str)

        self.scroll_chat_bottom()

    # ==========================================================
    # RENDER
    # ==========================================================

    def render_user_bubble(self, text, time_str):
        outer = tk.Frame(self.chat_frame, bg=COLORS["bg"])
        outer.pack(fill=tk.X, pady=4, padx=16)

        wrapper = tk.Frame(outer, bg=COLORS["bg"])
        wrapper.pack(side=tk.RIGHT)

        tk.Label(
            wrapper,
            text=text,
            bg=COLORS["purple"],
            fg="#ffffff",
            justify="left",
            wraplength=350,
            padx=12,
            pady=8,
            font=("Segoe UI", 10)
        ).pack(anchor="e")

        self.render_time_label(wrapper, time_str, "e")

    def render_bot_bubble(self, text, time_str):
        outer = tk.Frame(self.chat_frame, bg=COLORS["bg"])
        outer.pack(fill=tk.X, pady=4, padx=16)

        wrapper = tk.Frame(outer, bg=COLORS["bg"])
        wrapper.pack(side=tk.LEFT)

        bubble_frame = tk.Frame(
            wrapper,
            bg="#1b1f39",
            padx=12,
            pady=8
        )
        bubble_frame.pack(anchor="w")

        tk.Label(
            bubble_frame,
            text="🤖 MobileViet AI",
            bg="#1b1f39",
            fg="#c4b5fd",
            font=("Segoe UI", 8, "bold")
        ).pack(anchor="w")

        tk.Label(
            bubble_frame,
            text=text,
            bg="#1b1f39",
            fg="#ffffff",
            justify="left",
            wraplength=400,
            font=("Segoe UI", 10)
        ).pack(anchor="w", pady=(2, 0))

        self.render_time_label(wrapper, time_str, "w")

    def render_time_label(self, parent, time_str, anchor):
        tk.Label(
            parent,
            text=time_str,
            bg=COLORS["bg"],
            fg="#6f7288",
            font=("Segoe UI", 7)
        ).pack(anchor=anchor)

    # ==========================================================
    # HELPERS
    # ==========================================================

    def scroll_chat_bottom(self):
        self.chat_canvas.update_idletasks()
        self.chat_canvas.yview_moveto(1.0)

    def on_mousewheel(self, event):
        self.chat_canvas.yview_scroll(
            int(-1 * (event.delta / 120)),
            "units"
        )