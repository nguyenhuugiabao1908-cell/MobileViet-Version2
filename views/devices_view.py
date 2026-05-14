import os
import shutil
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from PIL import Image, ImageTk

from ui.base_view import BaseView
from forms.device_form import DeviceForm


class DevicesView(BaseView):
    CARD_WIDTH = 220
    IMAGE_SIZE = (150, 150)

    IMAGE_MAP = {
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
        "Samsung Galaxy A55": "samsung a55.jpg",
        "Sạc nhanh Samsung 45W": "OIP.jpg",
        "Tai nghe AirPods Pro 2": "tainghepro2.jpg",
        "Apple Watch Series 9": "applewatch9.jpg",
        "OPPO Reno 11F": "oppo11f.jpg",
        "Oppo Reno 11F": "oppo11f.jpg",
        "Xiaomi Redmi Note 13 Pro": "xiaomi13pro.jpg",
    }

    def __init__(self, parent, db, ai=None):
        super().__init__(
            parent,
            db,
            "📱 Sản phẩm MobileViet",
            "Danh sách thiết bị dạng thẻ (Card Grid)",
            ai
        )

        self.role = getattr(self.winfo_toplevel(), "user_role", "Quản trị viên")
        self.is_admin = self.role == "Quản trị viên"

        self.base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.img_dir = os.path.join(self.base_dir, "assets", "images")

        self.image_refs = []
        self.current_cols = 0
        self.devices_data = []

        self.build_toolbar()
        self.build_filters()
        self.build_card_canvas()

        self.search_var.trace_add("write", lambda *_: self.load_data())
        self.brand_filter.trace_add("write", lambda *_: self.load_data())
        self.category_filter.trace_add("write", lambda *_: self.load_data())
        self.status_filter.trace_add("write", lambda *_: self.load_data())

        self.load_filter_options()
        self.load_data()

    # ==========================================================
    # UI
    # ==========================================================

    def build_toolbar(self):
        add_command = self.add_item if self.is_admin else None

        self.search_var, self.toolbar = self.create_toolbar(
            self.content,
            add_cmd=add_command,
            refresh_cmd=self.refresh_all
        )

        self.remove_unused_toolbar_buttons()

    def remove_unused_toolbar_buttons(self):
        for widget in self.toolbar.winfo_children():
            if not isinstance(widget, tk.Button):
                continue

            text = widget.cget("text")

            if "Sửa" in text or "Xoá" in text or "Xóa" in text:
                widget.destroy()

    def build_filters(self):
        filter_frame = tk.Frame(self.content, bg="#0d0e18")
        filter_frame.pack(fill=tk.X, padx=20, pady=(0, 8))

        self.brand_filter = tk.StringVar(value="Tất cả")
        self.category_filter = tk.StringVar(value="Tất cả")
        self.status_filter = tk.StringVar(value="Tất cả")

        self.brand_cb = self.create_filter_combo(
            filter_frame,
            "Hãng:",
            self.brand_filter,
            ["Tất cả"],
            width=18
        )

        self.category_cb = self.create_filter_combo(
            filter_frame,
            "Loại:",
            self.category_filter,
            ["Tất cả", "Điện thoại", "Máy tính bảng", "Laptop", "Phụ kiện", "Đồng hồ"],
            width=18
        )

        self.status_cb = self.create_filter_combo(
            filter_frame,
            "Trạng thái:",
            self.status_filter,
            ["Tất cả", "Còn hàng", "Sắp hết", "Hết hàng"],
            width=15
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

    def create_filter_combo(self, parent, label, variable, values, width=15):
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

    def build_card_canvas(self):
        self.canvas = tk.Canvas(
            self.content,
            bg="#0d0e18",
            highlightthickness=0
        )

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
            lambda e: self.canvas.bind_all("<MouseWheel>", self.on_mousewheel)
        )
        self.canvas.bind(
            "<Leave>",
            lambda e: self.canvas.unbind_all("<MouseWheel>")
        )

    # ==========================================================
    # FILTER + DATA
    # ==========================================================

    def load_filter_options(self):
        try:
            devices = self.db.get_devices("")

            brands = sorted({row[2] for row in devices if row[2]})
            categories = sorted({row[3] for row in devices if row[3]})

            self.brand_cb["values"] = ["Tất cả"] + brands
            self.category_cb["values"] = ["Tất cả"] + categories

        except Exception:
            pass

    def clear_filters(self):
        self.brand_filter.set("Tất cả")
        self.category_filter.set("Tất cả")
        self.status_filter.set("Tất cả")
        self.search_var.set("")
        self.load_data()

    def load_data(self, keyword=None):
        keyword = (
            self.search_var.get().strip().lower()
            if keyword is None
            else keyword.strip().lower()
        )

        brand_selected = self.brand_filter.get()
        category_selected = self.category_filter.get()
        status_selected = self.status_filter.get()

        devices = self.db.get_devices(keyword)
        filtered_devices = []

        for row in devices:
            brand = row[2]
            category = row[3]
            status = row[9]

            if brand_selected != "Tất cả" and brand != brand_selected:
                continue

            if category_selected != "Tất cả" and category != category_selected:
                continue

            if status_selected != "Tất cả" and status != status_selected:
                continue

            filtered_devices.append(row)

        self.devices_data = filtered_devices
        self.render_cards()

    def refresh_all(self):
        self.load_filter_options()
        self.load_data()

    # ==========================================================
    # IMAGE
    # ==========================================================

    def get_real_image_path(self, image_path):
        if not image_path:
            return ""

        if os.path.isabs(image_path) and os.path.exists(image_path):
            return image_path

        path_from_project = os.path.join(self.base_dir, image_path)

        if os.path.exists(path_from_project):
            return path_from_project

        path_from_images = os.path.join(
            self.img_dir,
            os.path.basename(image_path)
        )

        if os.path.exists(path_from_images):
            return path_from_images

        return ""

    def create_photo_image(self, image_path):
        img = Image.open(image_path).resize(
            self.IMAGE_SIZE,
            Image.Resampling.LANCZOS
        )
        return ImageTk.PhotoImage(img)

    def create_empty_image(self):
        img = Image.new("RGB", self.IMAGE_SIZE, color="#2a2b3d")
        return ImageTk.PhotoImage(img)

    def load_product_image(self, device_name, db_image_path):
        real_db_path = self.get_real_image_path(db_image_path)

        if real_db_path:
            try:
                return self.create_photo_image(real_db_path)
            except Exception:
                pass

        mapped_file = self.IMAGE_MAP.get(device_name)

        if mapped_file:
            auto_path = os.path.join(self.img_dir, mapped_file)

            if os.path.exists(auto_path):
                try:
                    return self.create_photo_image(auto_path)
                except Exception:
                    pass

        return self.create_empty_image()

    # ==========================================================
    # CARD GRID
    # ==========================================================

    def on_mousewheel(self, event):
        self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def on_canvas_resize(self, event):
        self.canvas.itemconfig(self.canvas_window, width=event.width)

        new_cols = max(1, event.width // self.CARD_WIDTH)

        if new_cols != self.current_cols and self.devices_data:
            self.current_cols = new_cols
            self.render_cards()

    def render_cards(self):
        for widget in self.cards_frame.winfo_children():
            widget.destroy()

        self.image_refs.clear()

        cols = max(1, self.current_cols)

        for col in range(20):
            self.cards_frame.grid_columnconfigure(col, weight=0, uniform="")

        for col in range(cols):
            self.cards_frame.grid_columnconfigure(col, weight=1, uniform="equal_cols")

        for index, row in enumerate(self.devices_data):
            self.create_device_card(row, index, cols)

    def create_device_card(self, row, index, cols):
        card = tk.Frame(
            self.cards_frame,
            bg="#1a1b2e",
            highlightbackground="#2a2b3d",
            highlightthickness=1,
            padx=6,
            pady=6
        )

        card.grid(
            row=index // cols,
            column=index % cols,
            padx=6,
            pady=6,
            sticky="nsew"
        )

        card.grid_columnconfigure(0, weight=1)
        card.grid_rowconfigure(1, weight=1)

        device_id = row[0]
        device_name = row[1]
        category = row[3]
        ram = row[4]
        storage = row[5]
        cost_price = row[6]
        sale_price = row[7]
        stock = row[8]
        status = row[9]
        db_image_path = row[10] if len(row) > 10 else ""

        photo = self.load_product_image(device_name, db_image_path)
        self.image_refs.append(photo)

        tk.Label(card, image=photo, bg="#1a1b2e").grid(
            row=0,
            column=0,
            pady=(0, 10)
        )

        info_frame = tk.Frame(card, bg="#1a1b2e")
        info_frame.grid(row=1, column=0, sticky="nsew")

        self.add_card_label(
            info_frame,
            device_name,
            fg="#ffffff",
            font=("Segoe UI", 11, "bold"),
            wraplength=190,
            pady=(0, 2)
        )

        self.add_card_label(
            info_frame,
            self.format_money(sale_price),
            fg="#ef4444",
            font=("Segoe UI", 12, "bold"),
            pady=2
        )

        if self.is_admin:
            self.add_card_label(
                info_frame,
                f"Nhập: {self.format_money(cost_price)}",
                fg="#6f7288",
                font=("Segoe UI", 9)
            )

        specs = f"{ram} | {storage}" if ram != "N/A" else f"Loại: {category}"

        self.add_card_label(
            info_frame,
            specs,
            fg="#a7abc3",
            font=("Segoe UI", 9),
            pady=4
        )

        stock_qty = self.safe_int(stock)
        stock_color = self.get_stock_color(status)

        self.add_card_label(
            info_frame,
            f"Kho: {stock_qty} | {status}",
            fg=stock_color,
            font=("Segoe UI", 9, "bold")
        )

        if self.is_admin:
            self.create_card_buttons(card, device_id)

    def add_card_label(self, parent, text, fg, font, wraplength=None, pady=0):
        tk.Label(
            parent,
            text=text,
            bg="#1a1b2e",
            fg=fg,
            font=font,
            wraplength=wraplength
        ).pack(pady=pady)

    def create_card_buttons(self, card, device_id):
        btn_frame = tk.Frame(card, bg="#1a1b2e")
        btn_frame.grid(row=2, column=0, sticky="ew", pady=(10, 0))

        tk.Button(
            btn_frame,
            text="Sửa",
            command=lambda: self.edit_item(device_id),
            bg="#3b82f6",
            fg="white",
            bd=0,
            padx=5,
            cursor="hand2"
        ).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 2))

        tk.Button(
            btn_frame,
            text="🖼️ Ảnh",
            command=lambda: self.change_image(device_id),
            bg="#8b5cf6",
            fg="white",
            bd=0,
            padx=5,
            cursor="hand2"
        ).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(2, 2))

        tk.Button(
            btn_frame,
            text="Xoá",
            command=lambda: self.delete_item(device_id),
            bg="#ef4444",
            fg="white",
            bd=0,
            padx=5,
            cursor="hand2"
        ).pack(side=tk.RIGHT, expand=True, fill=tk.X, padx=(2, 0))

    # ==========================================================
    # ACTIONS
    # ==========================================================

    def add_item(self):
        DeviceForm(
            self.winfo_toplevel(),
            self.db,
            on_success=self.refresh_all
        )

    def edit_item(self, item_id):
        DeviceForm(
            self.winfo_toplevel(),
            self.db,
            device_id=item_id,
            on_success=self.refresh_all
        )

    def delete_item(self, item_id):
        if not messagebox.askyesno("Xác nhận", "Xoá thiết bị này?"):
            return

        self.db.delete("devices", item_id)
        self.refresh_all()

    def change_image(self, item_id):
        path = filedialog.askopenfilename(
            filetypes=[
                ("Images", "*.png;*.jpg;*.jpeg;*.webp")
            ]
        )

        if not path:
            return

        os.makedirs(self.img_dir, exist_ok=True)

        filename = os.path.basename(path)
        destination = os.path.join(self.img_dir, filename)

        try:
            shutil.copy(path, destination)

            relative_path = os.path.join("assets", "images", filename)
            device = self.db.get_by_id("devices", item_id)

            if not device:
                messagebox.showerror("Lỗi", "Không tìm thấy thiết bị cần đổi ảnh!")
                return

            payload = (*device[1:10], relative_path)

            self.db.update_device(item_id, payload)
            self.refresh_all()

        except Exception as e:
            messagebox.showerror("Lỗi", f"Không thể lưu ảnh: {e}")

    # ==========================================================
    # HELPERS
    # ==========================================================

    def format_money(self, value):
        try:
            return f"{float(value):,.0f}đ".replace(",", ".")
        except Exception:
            return "0đ"

    def safe_int(self, value):
        try:
            return int(value)
        except Exception:
            return 0

    def get_stock_color(self, status):
        if status == "Còn hàng":
            return "#10b981"

        if status == "Sắp hết":
            return "#f59e0b"

        return "#ef4444"