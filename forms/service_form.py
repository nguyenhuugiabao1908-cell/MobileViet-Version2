import tkinter as tk
from tkinter import ttk, messagebox
from ui.base_form import BaseForm

class ServiceForm(BaseForm):
    def __init__(self, root, db, service_id=None, prefill_customer="", prefill_device="", on_success=None):
        super().__init__(root, "Phiếu bảo hành / sửa chữa", db, on_success)
        self.service_id = service_id
        self.db = db
        # --- ĐÃ SỬA CHỖ GÂY LỖI: LƯU LẠI ROOT ĐỂ CHẠY HẸN GIỜ ---
        self.root = root 
        
        data = db.get_by_id("services", service_id) if service_id else None
        
        self.customer_names = [f"{c[0]} - {c[1]}" for c in db.get_customers()]
        default_cus = ""
        if data:
            default_cus = next((name for name in self.customer_names if name.startswith(f"{data[1]} -")), "")
        elif prefill_customer:
            default_cus = next((name for name in self.customer_names if prefill_customer in name), "")

        default_type = "Bảo hành" if prefill_device else "Sửa chữa"
        default_dev = data[3] if data else prefill_device

        # Vẫn dùng lệnh chuẩn để form hiển thị đầy đủ
        self.add_select("Khách hàng", "customer", self.customer_names or ["Chưa có khách hàng"], default_cus)
        self.add_select("Loại dịch vụ", "service_type", ["Sửa chữa", "Bảo hành"], data[2] if data else default_type)
        self.add_select("Thiết bị (Chọn máy đã mua hoặc gõ tên máy)", "device_name", [default_dev] if default_dev else [""], default_dev)
        self.add_field("Mô tả lỗi", "issue", data[4] if data else "")
        self.add_field("Phí dịch vụ", "fee", str(data[5]) if data else "0")
        self.add_select("Trạng thái", "status", ["Tiếp nhận", "Đang sửa", "Chờ linh kiện", "Hoàn thành", "Đã trả máy"], data[6] if data else "Tiếp nhận")
        
        self.add_save_button(self.save)
        
        self.cus_cb = None
        self.dev_cb = None
        
        # Bắt đúng cái cửa sổ con (Popup) đang nổi lên
        self.popup = None
        for w in self.root.winfo_children():
            if isinstance(w, tk.Toplevel):
                self.popup = w
        
        if self.popup:
            self.popup.geometry("450x600")
            # --- CHẠY HẸN GIỜ AN TOÀN TRÊN POPUP ---
            self.popup.after(200, self.setup_magic)

    def setup_magic(self):
        if not self.popup or not self.popup.winfo_exists(): return
        
        combos = []
        def find_cb(parent):
            for child in parent.winfo_children():
                if isinstance(child, ttk.Combobox):
                    combos.append(child)
                find_cb(child)
        
        try:
            find_cb(self.popup)
            if len(combos) >= 4:
                self.cus_cb = combos[0] 
                self.dev_cb = combos[2] 
                
                # Mở khoá ô Thiết bị
                self.dev_cb.configure(state="normal")
                self.cus_cb.bind("<<ComboboxSelected>>", self.load_customer_devices)
                
                if self.cus_cb.get():
                    self.load_customer_devices()
        except: pass

    def load_customer_devices(self, event=None):
        try:
            cus_str = self.cus_cb.get()
            if not cus_str or " - " not in cus_str: return
            
            cus_id = int(cus_str.split(" - ")[0])
            devices = self.db.get_purchased_devices(cus_id)
            
            if devices:
                self.dev_cb['values'] = devices
                if not self.dev_cb.get() or self.dev_cb.get() == "(Khách chưa mua máy nào)":
                    self.dev_cb.set(devices[0])
            else:
                self.dev_cb['values'] = ["(Khách chưa mua máy nào)"]
        except: pass

    def save(self):
        try:
            v = self.values()
            cus_str = v.get("customer", "")
            if not cus_str or " - " not in cus_str:
                messagebox.showwarning("Thiếu thông tin", "Vui lòng chọn khách hàng hợp lệ!")
                return
            
            customer_id = int(cus_str.split(" - ")[0])
            
            try: fee_val = float(v.get("fee", 0))
            except: fee_val = 0.0

            payload = (customer_id, v["service_type"], v["device_name"], v["issue"], fee_val, v["status"])
            
            if self.service_id:
                self.db.update_service(self.service_id, payload)
            else:
                self.db.add_service(payload)
                
            self.success()
        except Exception as e:
            messagebox.showerror("Lỗi", f"Không thể lưu phiếu: {e}")