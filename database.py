import sqlite3
from datetime import datetime, timedelta

class Database:
    def __init__(self, db_name="mobile_store.db"):
        self.conn = sqlite3.connect(db_name)
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.create_tables()
        self.seed_data()

    def create_tables(self):
        cur = self.conn.cursor()
        cur.execute("""
        CREATE TABLE IF NOT EXISTS devices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            brand TEXT NOT NULL,
            category TEXT NOT NULL,
            ram TEXT,
            storage TEXT,
            cost_price REAL DEFAULT 0,
            sale_price REAL DEFAULT 0,
            stock INTEGER DEFAULT 0,
            status TEXT DEFAULT 'Còn hàng',
            image_path TEXT DEFAULT '' 
        )
        """)
        cur.execute("""
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL, phone TEXT, email TEXT, address TEXT,
            level TEXT DEFAULT 'Thường', created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
        """)
        cur.execute("""
        CREATE TABLE IF NOT EXISTS employees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL, role TEXT, phone TEXT, email TEXT,
            salary REAL DEFAULT 0, status TEXT DEFAULT 'Đang làm'
        )
        """)
        cur.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER, device_id INTEGER, quantity INTEGER,
            total REAL, payment_method TEXT, status TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(customer_id) REFERENCES customers(id) ON DELETE SET NULL,
            FOREIGN KEY(device_id) REFERENCES devices(id) ON DELETE SET NULL
        )
        """)
        cur.execute("""
        CREATE TABLE IF NOT EXISTS services (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER, service_type TEXT, device_name TEXT, issue TEXT,
            fee REAL DEFAULT 0, status TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(customer_id) REFERENCES customers(id) ON DELETE SET NULL
        )
        """)
        cur.execute('''
            CREATE TABLE IF NOT EXISTS accounts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE, password TEXT, full_name TEXT, role TEXT
            )
        ''')
        cur.execute("SELECT COUNT(*) FROM accounts")
        if cur.fetchone()[0] == 0:
            cur.executemany("INSERT INTO accounts (username, password, full_name, role) VALUES (?,?,?,?)", [
                ('admin', 'admin123', 'Nguyễn Hữu Gia Bảo', 'Quản trị viên'),
                ('nhanvien', 'nv123', 'Nhân viên Bán hàng', 'Nhân viên')
            ])
        self.conn.commit()

    def authenticate(self, username, password):
        cur = self.conn.cursor()
        cur.execute("SELECT full_name, role FROM accounts WHERE username=? AND password=?", (username, password))
        return cur.fetchone()

    def seed_data(self):
        cur = self.conn.cursor()
        cur.execute("SELECT COUNT(*) FROM devices")
        if cur.fetchone()[0] > 0: return
        devices = [
            ("iPhone 15 Pro Max", "Apple", "Điện thoại", "8GB", "256GB", 25000000, 32990000, 8, "Còn hàng", ""),
            ("iPhone 14", "Apple", "Điện thoại", "6GB", "128GB", 14500000, 18990000, 10, "Còn hàng", ""),
            ("Samsung Galaxy S24 Ultra", "Samsung", "Điện thoại", "12GB", "256GB", 22000000, 29990000, 6, "Còn hàng", ""),
            ("Samsung Galaxy A55", "Samsung", "Điện thoại", "8GB", "256GB", 7800000, 9990000, 14, "Còn hàng", ""),
            ("Xiaomi Redmi Note 13 Pro", "Xiaomi", "Điện thoại", "8GB", "256GB", 5200000, 6990000, 18, "Còn hàng", ""),
            ("OPPO Reno 11F", "OPPO", "Điện thoại", "8GB", "256GB", 6200000, 8490000, 9, "Còn hàng", ""),
            ("iPad Air M2", "Apple", "Máy tính bảng", "8GB", "128GB", 13500000, 16990000, 5, "Còn hàng", ""),
            ("Apple Watch Series 9", "Apple", "Đồng hồ", "N/A", "64GB", 7800000, 9990000, 4, "Sắp hết", ""),
            ("Tai nghe AirPods Pro 2", "Apple", "Phụ kiện", "N/A", "N/A", 4300000, 5790000, 20, "Còn hàng", ""),
            ("Sạc nhanh Samsung 45W", "Samsung", "Phụ kiện", "N/A", "N/A", 350000, 690000, 30, "Còn hàng", ""),
        ]
        customers = [
            ("Nguyễn Văn An", "0912345678", "an@gmail.com", "Hà Nội", "Vàng"),
            ("Trần Thị Bình", "0988123456", "binh@gmail.com", "TP.HCM", "Bạc"),
            ("Lê Quốc Cường", "0909555666", "cuong@gmail.com", "Đà Nẵng", "Thường"),
        ]
        employees = [
            ("Nguyễn Hữu Gia Bảo", "Quản lý", "0900000001", "admin@mobileviet.vn", 25000000, "Đang làm"),
            ("Phạm Minh Đức", "Bán hàng", "0900000002", "duc@mobileviet.vn", 12000000, "Đang làm"),
            ("Hoàng Gia Huy", "Kỹ thuật", "0900000003", "huy@mobileviet.vn", 15000000, "Đang làm"),
        ]
        cur.executemany("INSERT INTO devices(name, brand, category, ram, storage, cost_price, sale_price, stock, status, image_path) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", devices)
        cur.executemany("INSERT INTO customers(name, phone, email, address, level) VALUES (?, ?, ?, ?, ?)", customers)
        cur.executemany("INSERT INTO employees(name, role, phone, email, salary, status) VALUES (?, ?, ?, ?, ?, ?)", employees)
        self.conn.commit()
        
        self.add_order((1, 1, 1, 32990000, "Chuyển khoản", "Đã thanh toán"))
        self.add_order((2, 4, 1, 9990000, "Tiền mặt", "Đã thanh toán"))
        self.add_service((1, "Sửa chữa", "iPhone 15 Pro Max", "Khách làm rơi vỡ màn hình", 2500000, "Đang sửa chữa"))
        self.add_service((2, "Bảo hành", "Samsung Galaxy S24 Ultra", "Máy sạc không vào, chai pin", 0, "Chờ linh kiện"))
        self.add_service((3, "Sửa chữa", "iPad Air M2", "Treo logo, cần chạy lại phần mềm", 150000, "Đã hoàn thành"))

    def count(self, table):
        cur = self.conn.cursor()
        cur.execute(f"SELECT COUNT(*) FROM {table}")
        return cur.fetchone()[0]

    # =========================================================================
    # AUTO-DỒN HÀNG: XỬ LÝ CHO CẢ ĐƠN HÀNG VÀ KHÁCH HÀNG
    # =========================================================================
    def delete(self, table, item_id):
        cur = self.conn.cursor()
        
        # Tắt kiểm tra khóa ngoại tạm thời để cho phép dồn ID
        self.conn.execute("PRAGMA foreign_keys = OFF")
        
        cur.execute(f"DELETE FROM {table} WHERE id=?", (item_id,))
        
        if table == "orders":
            try:
                cur.execute("DELETE FROM installment_tracking WHERE order_id=?", (item_id,))
                cur.execute("DELETE FROM installment_logs WHERE order_id=?", (item_id,))
            except: pass
            
            cur.execute("SELECT id FROM orders ORDER BY id ASC")
            for new_id, (old_id,) in enumerate(cur.fetchall(), 1):
                if old_id != new_id:
                    try: cur.execute("UPDATE installment_tracking SET order_id = ? WHERE order_id = ?", (-new_id, old_id))
                    except: pass
                    try: cur.execute("UPDATE installment_logs SET order_id = ? WHERE order_id = ?", (-new_id, old_id))
                    except: pass
                    cur.execute("UPDATE orders SET id = ? WHERE id = ?", (-new_id, old_id))
                    
            try: cur.execute("UPDATE installment_tracking SET order_id = -order_id WHERE order_id < 0")
            except: pass
            try: cur.execute("UPDATE installment_logs SET order_id = -order_id WHERE order_id < 0")
            except: pass
            cur.execute("UPDATE orders SET id = -id WHERE id < 0")
            try: cur.execute("UPDATE sqlite_sequence SET seq = (SELECT COALESCE(MAX(id), 0) FROM orders) WHERE name = 'orders'")
            except: pass

        elif table == "customers":
            cur.execute("SELECT id FROM customers ORDER BY id ASC")
            for new_id, (old_id,) in enumerate(cur.fetchall(), 1):
                if old_id != new_id:
                    # Chạy sang sửa lại ID cho các bảng có liên quan đến ông khách này
                    try: cur.execute("UPDATE orders SET customer_id = ? WHERE customer_id = ?", (-new_id, old_id))
                    except: pass
                    try: cur.execute("UPDATE services SET customer_id = ? WHERE customer_id = ?", (-new_id, old_id))
                    except: pass
                    cur.execute("UPDATE customers SET id = ? WHERE id = ?", (-new_id, old_id))
            
            # Lật ngược dấu lại cho đúng
            try: cur.execute("UPDATE orders SET customer_id = -customer_id WHERE customer_id < 0")
            except: pass
            try: cur.execute("UPDATE services SET customer_id = -customer_id WHERE customer_id < 0")
            except: pass
            cur.execute("UPDATE customers SET id = -id WHERE id < 0")
            try: cur.execute("UPDATE sqlite_sequence SET seq = (SELECT COALESCE(MAX(id), 0) FROM customers) WHERE name = 'customers'")
            except: pass

        self.conn.commit()
        # Bật lại hệ thống bảo vệ khóa ngoại
        self.conn.execute("PRAGMA foreign_keys = ON")

    def get_by_id(self, table, item_id):
        cur = self.conn.cursor()
        cur.execute(f"SELECT * FROM {table} WHERE id=?", (item_id,))
        return cur.fetchone()

    def get_devices(self, keyword=""):
        cur = self.conn.cursor()
        keyword = f"%{keyword}%"
        cur.execute("""
        SELECT id, name, brand, category, ram, storage, cost_price, sale_price, stock, status, image_path
        FROM devices
        WHERE name LIKE ? OR brand LIKE ? OR category LIKE ?
        ORDER BY id DESC
        """, (keyword, keyword, keyword))
        return cur.fetchall()

    def add_device(self, payload):
        cur = self.conn.cursor()
        cur.execute("INSERT INTO devices(name, brand, category, ram, storage, cost_price, sale_price, stock, status, image_path) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", payload)
        self.conn.commit()

    def update_device(self, item_id, payload):
        cur = self.conn.cursor()
        cur.execute("UPDATE devices SET name=?, brand=?, category=?, ram=?, storage=?, cost_price=?, sale_price=?, stock=?, status=?, image_path=? WHERE id=?", (*payload, item_id))
        self.conn.commit()

    # --- ĐÃ SỬA: SẮP XẾP KHÁCH HÀNG THEO ID ASC (Số 1 lên đầu) ---
    def get_customers(self):
        cur = self.conn.cursor()
        cur.execute("SELECT id, name, phone, email, address, level, created_at FROM customers ORDER BY id ASC")
        return cur.fetchall()

    def add_customer(self, payload):
        cur = self.conn.cursor()
        cur.execute("INSERT INTO customers(name, phone, email, address, level) VALUES (?, ?, ?, ?, ?)", payload)
        self.conn.commit()

    def update_customer(self, item_id, payload):
        cur = self.conn.cursor()
        cur.execute("UPDATE customers SET name=?, phone=?, email=?, address=?, level=? WHERE id=?", (*payload, item_id))
        self.conn.commit()

    def get_employees(self):
        cur = self.conn.cursor()
        cur.execute("SELECT id, name, role, phone, email, salary, status FROM employees ORDER BY id ASC")
        return cur.fetchall()

    def add_employee(self, payload):
        cur = self.conn.cursor()
        cur.execute("INSERT INTO employees(name, role, phone, email, salary, status) VALUES (?, ?, ?, ?, ?, ?)", payload)
        self.conn.commit()

    def update_employee(self, item_id, payload):
        cur = self.conn.cursor()
        cur.execute("UPDATE employees SET name=?, role=?, phone=?, email=?, salary=?, status=? WHERE id=?", (*payload, item_id))
        self.conn.commit()

    def add_order(self, payload):
        customer_id, device_id, quantity, total, payment_method, status = payload
        cur = self.conn.cursor()
        cur.execute("INSERT INTO orders(customer_id, device_id, quantity, total, payment_method, status) VALUES (?, ?, ?, ?, ?, ?)", payload)
        cur.execute("UPDATE devices SET stock = stock - ? WHERE id = ?", (quantity, device_id))
        cur.execute("UPDATE devices SET status = CASE WHEN stock <= 0 THEN 'Hết hàng' WHEN stock <= 5 THEN 'Sắp hết' ELSE 'Còn hàng' END WHERE id = ?", (device_id,))
        self.conn.commit()

    def get_orders(self):
        cur = self.conn.cursor()
        cur.execute("""
        SELECT orders.id, COALESCE(customers.name, 'Khách đã xoá'), COALESCE(devices.name, 'Thiết bị đã xoá'),
        orders.quantity, orders.total, orders.payment_method, orders.status, orders.created_at
        FROM orders LEFT JOIN customers ON orders.customer_id = customers.id
        LEFT JOIN devices ON orders.device_id = devices.id ORDER BY orders.id ASC
        """)
        return cur.fetchall()

    def get_purchased_devices(self, customer_id):
        cur = self.conn.cursor()
        cur.execute("""
        SELECT DISTINCT devices.name 
        FROM orders 
        JOIN devices ON orders.device_id = devices.id 
        WHERE orders.customer_id = ?
        """, (customer_id,))
        return [row[0] for row in cur.fetchall()]

    def add_service(self, payload):
        cur = self.conn.cursor()
        cur.execute("INSERT INTO services(customer_id, service_type, device_name, issue, fee, status) VALUES (?, ?, ?, ?, ?, ?)", payload)
        self.conn.commit()

    def get_services(self):
        cur = self.conn.cursor()
        cur.execute("""
        SELECT services.id, COALESCE(customers.name, 'Khách đã xoá'), services.service_type, services.device_name,
        services.issue, services.fee, services.status, services.created_at
        FROM services LEFT JOIN customers ON services.customer_id = customers.id ORDER BY services.id DESC
        """)
        return cur.fetchall()
    
    def update_service(self, item_id, payload):
        cur = self.conn.cursor()
        cur.execute("""
        UPDATE services
        SET customer_id=?, service_type=?, device_name=?, issue=?, fee=?, status=?
        WHERE id=?
        """, (*payload, item_id))
        self.conn.commit()

    def get_warranty_list(self):
        cur = self.conn.cursor()
        cur.execute("""
        SELECT orders.id, COALESCE(customers.name, 'Khách đã xoá'), COALESCE(devices.name, 'Thiết bị đã xoá'),
        orders.created_at, orders.created_at, orders.status FROM orders
        LEFT JOIN customers ON orders.customer_id = customers.id LEFT JOIN devices ON orders.device_id = devices.id ORDER BY orders.id ASC
        """)
        rows = []
        for row in cur.fetchall():
            order_id, customer, device, sale_date, _, status = row
            try: dt = datetime.strptime(sale_date.split(".")[0], "%Y-%m-%d %H:%M:%S")
            except: dt = datetime.now()
            rows.append((order_id, customer, device, sale_date, (dt + timedelta(days=365)).strftime("%Y-%m-%d"), status))
        return rows

    def get_payments(self):
        cur = self.conn.cursor()
        cur.execute("""
        SELECT orders.id, 'DH' || printf('%05d', orders.id), COALESCE(customers.name, 'Khách đã xoá'),
        orders.total, orders.payment_method, orders.created_at FROM orders
        LEFT JOIN customers ON orders.customer_id = customers.id ORDER BY orders.id ASC
        """)
        return cur.fetchall()

    def count_sold_devices(self):
        cur = self.conn.cursor()
        cur.execute("SELECT COALESCE(SUM(quantity), 0) FROM orders")
        return cur.fetchone()[0]

    def total_revenue(self):
        cur = self.conn.cursor()
        cur.execute("SELECT COALESCE(SUM(total), 0) FROM orders WHERE status='Đã thanh toán'")
        return cur.fetchone()[0]

    def analytics_summary(self):
        return {
            "total_devices": self.count("devices"),
            "low_stock": self.conn.cursor().execute("SELECT COUNT(*) FROM devices WHERE stock <= 5").fetchone()[0],
            "orders": self.count("orders"),
            "revenue": self.total_revenue(),
        }

    def best_sellers(self):
        cur = self.conn.cursor()
        cur.execute("SELECT devices.name, SUM(orders.quantity) as sold FROM orders JOIN devices ON orders.device_id = devices.id GROUP BY devices.id ORDER BY sold DESC LIMIT 5")
        return cur.fetchall()

    def low_stock_devices(self):
        cur = self.conn.cursor()
        cur.execute("SELECT name, stock FROM devices WHERE stock <= 5 ORDER BY stock ASC")
        return cur.fetchall()

    def get_employee_report(self):
        cur = self.conn.cursor()
        cur.execute("SELECT id, name, role, phone, salary, status FROM employees ORDER BY role, name")
        return cur.fetchall()