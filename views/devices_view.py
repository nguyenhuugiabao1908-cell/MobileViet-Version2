import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import os
import shutil
from PIL import Image, ImageTk
from ui.base_view import BaseView
from forms.device_form import DeviceForm


class DevicesView(BaseView):
    def __init__(self, parent, db, ai=None):
        super().__init__(
            parent,
            db,
            "📱 Sản phẩm MobileViet",
            "Danh sách thiết bị dạng thẻ (Card Grid)",
            ai
        )

        self.role = getattr(self.winfo_toplevel(), "user_role", "Quản trị viên")

        # Đường dẫn gốc của project CK_Python
        self.base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

        # Đường dẫn ảnh tương đối trong project
        self.img_dir = os.path.join(self.base_dir, "assets", "images")

        add_command = self.add_item if self.role == "Quản trị viên" else None
        self.search_var, self.toolbar = self.create_toolbar(
            self.content,
            add_cmd=add_command,
            refresh_cmd=self.load_data
        )

        for widget in self.toolbar.winfo_children():
            if isinstance(widget, tk.Button) and (
                "Sửa" in widget.cget("text") or "Xoá" in widget.cget("text")
            ):
                widget.destroy()

        self.canvas = tk.Canvas(self.content, bg="#0d0e18", highlightthickness=0)
        self.scrollbar = ttk.Scrollbar(
            self.content,
            orient="vertical",
            command=self.canvas.yview
        )
        self.canvas.configure(yscrollcommand=self.scrollbar.set)

        self.scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.cards_frame = tk.Frame(self.canvas, bg="#0d0e18")
        self.canvas_window = self.canvas.create_window(
            (0, 0),
            window=self.cards_frame,
            anchor="nw"
        )

        self.cards_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )
        self.canvas.bind("<Configure>", self.on_canvas_resize)
        self.canvas.bind(
            "<Enter>",
            lambda e: self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)
        )
        self.canvas.bind(
            "<Leave>",
            lambda e: self.canvas.unbind_all("<MouseWheel>")
        )

        self.image_refs = []
        self.current_cols = 0
        self.devices_data = []

        self.search_var.trace_add(
            "write",
            lambda *_: self.load_data(self.search_var.get())
        )
        self.load_data()

    def _on_mousewheel(self, event):
        self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def on_canvas_resize(self, event):
        self.canvas.itemconfig(self.canvas_window, width=event.width)
        card_width = 220
        new_cols = max(1, event.width // card_width)

        if new_cols != self.current_cols and self.devices_data:
            self.current_cols = new_cols
            self.render_cards()

    def load_data(self, keyword=""):
        self.devices_data = self.db.get_devices(keyword)
        self.render_cards()

    def get_real_image_path(self, image_path):
        """
        Chuyển đường dẫn ảnh trong database thành đường dẫn thật trên máy.
        Hỗ trợ cả:
        - assets/images/ten_anh.jpg
        - D:/.../ten_anh.jpg
        - ten_anh.jpg
        """
        if not image_path:
            return ""

        # Nếu là đường dẫn tuyệt đối và file tồn tại
        if os.path.isabs(image_path) and os.path.exists(image_path):
            return image_path

        # Nếu DB lưu kiểu: assets/images/abc.jpg
        path_from_project = os.path.join(self.base_dir, image_path)
        if os.path.exists(path_from_project):
            return path_from_project

        # Nếu DB chỉ lưu tên file: abc.jpg
        path_from_images = os.path.join(self.img_dir, os.path.basename(image_path))
        if os.path.exists(path_from_images):
            return path_from_images

        return ""

    def load_product_image(self, device_name, db_img_path):
        """
        Ưu tiên:
        1. Ảnh trong database
        2. Ảnh tự map theo tên sản phẩm
        3. Ảnh trống mặc định
        """
        photo = None

        img_map = {
            "Iphone 14": "ip14.jpg",
            "iPhone 14": "ip14.jpg",

            "Iphone 14 Pro Max": "ip14prm.jpg",
            "iPhone 14 Pro Max": "ip14prm.jpg",

            "Iphone 15": "ip15prm.jpg",
            "iPhone 15": "ip15prm.jpg",

            "Iphone 15 Pro Max": "ip15prm.jpg",
            "iPhone 15 Pro Max": "ip15prm.jpg",

            "Iphone 17 Pro Max": "ip17prm.jpg",
            "iPhone 17 Pro Max": "ip17prm.jpg",

            "iPad Air M2": "ipadm2.jpg",
            "IPad Air M2": "ipadm2.jpg",

            "Samsung S24": "sss24.jpg",
            "Samsung Galaxy S24 Ultra": "samsungs24ultra.jpg",

            "Sạc nhanh Samsung 45W": "OIP.jpg",
            "Tai nghe AirPods Pro 2": "tainghepro2.jpg",
            "Apple Watch Series 9": "applewatch9.jpg",

            "OPPO Reno 11F": "oppo11f.jpg",
            "Oppo Reno 11F": "oppo11f.jpg",

            "Xiaomi Redmi Note 13 Pro": "xiaomi13pro.jpg",
            "Samsung Galaxy A55": "samsung a55.jpg",
        }

        # Ưu tiên 1: ảnh đã lưu trong database
        real_db_path = self.get_real_image_path(db_img_path)
        if real_db_path:
            try:
                img = Image.open(real_db_path).resize(
                    (150, 150),
                    Image.Resampling.LANCZOS
                )
                photo = ImageTk.PhotoImage(img)
                return photo
            except Exception:
                pass

        # Ưu tiên 2: tự lấy ảnh theo tên sản phẩm
        if device_name in img_map:
            auto_path = os.path.join(self.img_dir, img_map[device_name])

            if os.path.exists(auto_path):
                try:
                    img = Image.open(auto_path).resize(
                        (150, 150),
                        Image.Resampling.LANCZOS
                    )
                    photo = ImageTk.PhotoImage(img)
                    return photo
                except Exception:
                    pass

        # Dự phòng: ảnh nền trống
        img = Image.new("RGB", (150, 150), color="#2a2b3d")
        photo = ImageTk.PhotoImage(img)
        return photo

    def render_cards(self):
        for widget in self.cards_frame.winfo_children():
            widget.destroy()

        self.image_refs.clear()

        cols = max(1, self.current_cols)

        for c in range(20):
            self.cards_frame.grid_columnconfigure(c, weight=0, uniform="")

        for c in range(cols):
            self.cards_frame.grid_columnconfigure(c, weight=1, uniform="equal_cols")

        for i, row in enumerate(self.devices_data):
            card = tk.Frame(
                self.cards_frame,
                bg="#1a1b2e",
                highlightbackground="#2a2b3d",
                highlightthickness=1,
                padx=6,
                pady=6
            )
            card.grid(row=i // cols, column=i % cols, padx=6, pady=6, sticky="nsew")

            card.grid_columnconfigure(0, weight=1)
            card.grid_rowconfigure(1, weight=1)

            device_name = row[1]
            db_img_path = row[10] if len(row) > 10 else ""

            photo = self.load_product_image(device_name, db_img_path)

            self.image_refs.append(photo)

            tk.Label(card, image=photo, bg="#1a1b2e").grid(
                row=0,
                column=0,
                pady=(0, 10)
            )

            info_frame = tk.Frame(card, bg="#1a1b2e")
            info_frame.grid(row=1, column=0, sticky="nsew")

            tk.Label(
                info_frame,
                text=device_name,
                bg="#1a1b2e",
                fg="#ffffff",
                font=("Segoe UI", 11, "bold"),
                wraplength=190
            ).pack(pady=(0, 2))

            tk.Label(
                info_frame,
                text=f"{row[7]:,.0f}đ".replace(",", "."),
                bg="#1a1b2e",
                fg="#ef4444",
                font=("Segoe UI", 12, "bold")
            ).pack(pady=2)

            if self.role == "Quản trị viên":
                tk.Label(
                    info_frame,
                    text=f"Nhập: {row[6]:,.0f}đ".replace(",", "."),
                    bg="#1a1b2e",
                    fg="#6f7288",
                    font=("Segoe UI", 9)
                ).pack()

            specs = f"{row[4]} | {row[5]}" if row[4] != "N/A" else f"Loại: {row[3]}"

            tk.Label(
                info_frame,
                text=specs,
                bg="#1a1b2e",
                fg="#a7abc3",
                font=("Segoe UI", 9)
            ).pack(pady=4)

            try:
                stock_qty = int(row[8])
            except Exception:
                stock_qty = 0

            status_text = row[9]

            if status_text == "Còn hàng":
                stock_color = "#10b981"
            elif status_text == "Sắp hết":
                stock_color = "#f59e0b"
            else:
                stock_color = "#ef4444"

            tk.Label(
                info_frame,
                text=f"Kho: {stock_qty} | {status_text}",
                bg="#1a1b2e",
                fg=stock_color,
                font=("Segoe UI", 9, "bold")
            ).pack()

            if self.role == "Quản trị viên":
                btn_frame = tk.Frame(card, bg="#1a1b2e")
                btn_frame.grid(row=2, column=0, sticky="ew", pady=(10, 0))

                tk.Button(
                    btn_frame,
                    text="Sửa",
                    command=lambda id=row[0]: self.edit_item(id),
                    bg="#3b82f6",
                    fg="white",
                    bd=0,
                    padx=5,
                    cursor="hand2"
                ).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 2))

                tk.Button(
                    btn_frame,
                    text="🖼️ Ảnh",
                    command=lambda id=row[0]: self.change_image(id),
                    bg="#8b5cf6",
                    fg="white",
                    bd=0,
                    padx=5,
                    cursor="hand2"
                ).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(2, 2))

                tk.Button(
                    btn_frame,
                    text="Xoá",
                    command=lambda id=row[0]: self.delete_item(id),
                    bg="#ef4444",
                    fg="white",
                    bd=0,
                    padx=5,
                    cursor="hand2"
                ).pack(side=tk.RIGHT, expand=True, fill=tk.X, padx=(2, 0))

    def add_item(self):
        DeviceForm(self.winfo_toplevel(), self.db, on_success=self.load_data)

    def edit_item(self, item_id):
        DeviceForm(
            self.winfo_toplevel(),
            self.db,
            device_id=item_id,
            on_success=self.load_data
        )

    def delete_item(self, item_id):
        if messagebox.askyesno("Xác nhận", "Xoá thiết bị này?"):
            self.db.delete("devices", item_id)
            self.load_data()

    def change_image(self, item_id):
        path = filedialog.askopenfilename(
            filetypes=[
                ("Images", "*.png;*.jpg;*.jpeg;*.webp")
            ]
        )

        if path:
            os.makedirs(self.img_dir, exist_ok=True)

            filename = os.path.basename(path)
            dest = os.path.join(self.img_dir, filename)

            try:
                shutil.copy(path, dest)

                # Lưu đường dẫn tương đối vào database để máy khác vẫn chạy được
                relative_dest = os.path.join("assets", "images", filename)

                data = self.db.get_by_id("devices", item_id)
                payload = (*data[1:10], relative_dest)

                self.db.update_device(item_id, payload)
                self.load_data()

            except Exception as e:
                messagebox.showerror("Lỗi", f"Không thể lưu ảnh: {e}")