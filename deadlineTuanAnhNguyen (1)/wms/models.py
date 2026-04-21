"""
Warehouse Management System - Database Models
===============================================
Toàn bộ thiết kế cơ sở dữ liệu cho hệ thống quản lý kho.
"""

from datetime import datetime, timezone
from extensions import db
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash


# ============================================================
# 1. USER - Quản lý người dùng & Phân quyền
# ============================================================
class User(UserMixin, db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    full_name = db.Column(db.String(150), nullable=False)
    phone = db.Column(db.String(20))
    role = db.Column(db.String(10), nullable=False, default='user')  # 'admin' or 'user'
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    inbound_orders = db.relationship('InboundOrder', backref='created_by_user', lazy='dynamic')
    outbound_orders = db.relationship('OutboundOrder', backref='created_by_user', lazy='dynamic')
    inventory_checks = db.relationship('InventoryCheck', backref='checked_by_user', lazy='dynamic')
    orders = db.relationship('Order', backref='created_by_user', lazy='dynamic')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def is_admin(self):
        return self.role == 'admin'

    def __repr__(self):
        return f'<User {self.username}>'


# ============================================================
# 2. CATEGORY - Danh mục sản phẩm
# ============================================================
class Category(db.Model):
    __tablename__ = 'categories'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    products = db.relationship('Product', backref='category', lazy='dynamic')

    def __repr__(self):
        return f'<Category {self.name}>'


# ============================================================
# 3. PRODUCT - Sản phẩm
# ============================================================
class Product(db.Model):
    __tablename__ = 'products'

    id = db.Column(db.Integer, primary_key=True)
    sku = db.Column(db.String(50), unique=True, nullable=False, index=True)
    name = db.Column(db.String(200), nullable=False)
    image = db.Column(db.String(300))  # Đường dẫn file ảnh
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=True)
    unit = db.Column(db.String(30), nullable=False, default='Cái')  # Đơn vị tính
    cost_price = db.Column(db.Float, nullable=False, default=0)  # Giá nhập
    sell_price = db.Column(db.Float, nullable=False, default=0)  # Giá bán
    quantity = db.Column(db.Integer, nullable=False, default=0)  # Tồn kho hiện tại
    min_quantity = db.Column(db.Integer, nullable=False, default=10)  # Tồn kho tối thiểu
    description = db.Column(db.Text)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    inbound_items = db.relationship('InboundOrderItem', backref='product', lazy='dynamic')
    outbound_items = db.relationship('OutboundOrderItem', backref='product', lazy='dynamic')
    order_items = db.relationship('OrderItem', backref='product', lazy='dynamic')
    stock_transactions = db.relationship('StockTransaction', backref='product', lazy='dynamic')
    inventory_checks = db.relationship('InventoryCheck', backref='product', lazy='dynamic')

    @property
    def is_low_stock(self):
        """Kiểm tra hàng sắp hết (dưới mức tối thiểu)"""
        return self.quantity <= self.min_quantity

    @property
    def stock_value(self):
        """Giá trị tồn kho = Số lượng × Giá nhập"""
        return self.quantity * self.cost_price

    def __repr__(self):
        return f'<Product {self.sku} - {self.name}>'


# ============================================================
# 4. SUPPLIER - Nhà cung cấp
# ============================================================
class Supplier(db.Model):
    __tablename__ = 'suppliers'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    contact_person = db.Column(db.String(150))
    phone = db.Column(db.String(20))
    email = db.Column(db.String(120))
    address = db.Column(db.Text)
    tax_code = db.Column(db.String(50))  # Mã số thuế
    notes = db.Column(db.Text)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    inbound_orders = db.relationship('InboundOrder', backref='supplier', lazy='dynamic')

    def __repr__(self):
        return f'<Supplier {self.name}>'


# ============================================================
# 5. CUSTOMER - Khách hàng / Đại lý nhận hàng
# ============================================================
class Customer(db.Model):
    __tablename__ = 'customers'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    customer_type = db.Column(db.String(20), default='retail')  # 'retail', 'wholesale', 'agent'
    contact_person = db.Column(db.String(150))
    phone = db.Column(db.String(20))
    email = db.Column(db.String(120))
    address = db.Column(db.Text)
    tax_code = db.Column(db.String(50))
    notes = db.Column(db.Text)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    outbound_orders = db.relationship('OutboundOrder', backref='customer', lazy='dynamic')
    orders = db.relationship('Order', backref='customer', lazy='dynamic')

    def __repr__(self):
        return f'<Customer {self.name}>'


# ============================================================
# 6. INBOUND ORDER - Phiếu nhập kho
# ============================================================
class InboundOrder(db.Model):
    __tablename__ = 'inbound_orders'

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(30), unique=True, nullable=False, index=True)  # PN-20250328-001
    supplier_id = db.Column(db.Integer, db.ForeignKey('suppliers.id'), nullable=False)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    status = db.Column(db.String(20), default='pending')  # pending, completed, cancelled
    total_amount = db.Column(db.Float, default=0)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    completed_at = db.Column(db.DateTime)

    # Relationships
    items = db.relationship('InboundOrderItem', backref='inbound_order',
                            lazy='dynamic', cascade='all, delete-orphan')

    def calculate_total(self):
        """Tính tổng tiền phiếu nhập"""
        self.total_amount = sum(item.subtotal for item in self.items)

    def __repr__(self):
        return f'<InboundOrder {self.code}>'


class InboundOrderItem(db.Model):
    __tablename__ = 'inbound_order_items'

    id = db.Column(db.Integer, primary_key=True)
    inbound_order_id = db.Column(db.Integer, db.ForeignKey('inbound_orders.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    unit_price = db.Column(db.Float, nullable=False)  # Giá nhập tại thời điểm nhập

    @property
    def subtotal(self):
        return self.quantity * self.unit_price

    def __repr__(self):
        return f'<InboundOrderItem product={self.product_id} qty={self.quantity}>'


# ============================================================
# 7. OUTBOUND ORDER - Phiếu xuất kho
# ============================================================
class OutboundOrder(db.Model):
    __tablename__ = 'outbound_orders'

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(30), unique=True, nullable=False, index=True)  # PX-20250328-001
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.id'), nullable=False)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    status = db.Column(db.String(20), default='pending')  # pending, completed, cancelled
    total_amount = db.Column(db.Float, default=0)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    completed_at = db.Column(db.DateTime)

    # Relationships
    items = db.relationship('OutboundOrderItem', backref='outbound_order',
                            lazy='dynamic', cascade='all, delete-orphan')

    def calculate_total(self):
        """Tính tổng tiền phiếu xuất"""
        self.total_amount = sum(item.subtotal for item in self.items)

    def __repr__(self):
        return f'<OutboundOrder {self.code}>'


class OutboundOrderItem(db.Model):
    __tablename__ = 'outbound_order_items'

    id = db.Column(db.Integer, primary_key=True)
    outbound_order_id = db.Column(db.Integer, db.ForeignKey('outbound_orders.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    unit_price = db.Column(db.Float, nullable=False)  # Giá bán tại thời điểm xuất

    @property
    def subtotal(self):
        return self.quantity * self.unit_price

    def __repr__(self):
        return f'<OutboundOrderItem product={self.product_id} qty={self.quantity}>'


# ============================================================
# 8. ORDER - Đơn đặt hàng từ khách
# ============================================================
class Order(db.Model):
    __tablename__ = 'orders'

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(30), unique=True, nullable=False, index=True)  # DH-20250328-001
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.id'), nullable=False)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    status = db.Column(db.String(20), default='pending')
    # pending -> processing -> shipped -> completed / cancelled
    total_amount = db.Column(db.Float, default=0)
    notes = db.Column(db.Text)
    outbound_order_id = db.Column(db.Integer, db.ForeignKey('outbound_orders.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    items = db.relationship('OrderItem', backref='order',
                            lazy='dynamic', cascade='all, delete-orphan')
    outbound_order = db.relationship('OutboundOrder', backref='order', uselist=False,
                                     foreign_keys=[outbound_order_id])

    STATUS_FLOW = {
        'pending': ['processing', 'cancelled'],
        'processing': ['shipped', 'cancelled'],
        'shipped': ['completed'],
        'completed': [],
        'cancelled': [],
    }

    STATUS_LABELS = {
        'pending': 'Chờ duyệt',
        'processing': 'Đang xử lý',
        'shipped': 'Đã xuất kho',
        'completed': 'Hoàn thành',
        'cancelled': 'Đã hủy',
    }

    def can_transition_to(self, new_status):
        return new_status in self.STATUS_FLOW.get(self.status, [])

    @property
    def status_label(self):
        return self.STATUS_LABELS.get(self.status, self.status)

    def calculate_total(self):
        self.total_amount = sum(item.subtotal for item in self.items)

    def __repr__(self):
        return f'<Order {self.code}>'


class OrderItem(db.Model):
    __tablename__ = 'order_items'

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('orders.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    unit_price = db.Column(db.Float, nullable=False)

    @property
    def subtotal(self):
        return self.quantity * self.unit_price

    def __repr__(self):
        return f'<OrderItem product={self.product_id} qty={self.quantity}>'


# ============================================================
# 9. INVENTORY CHECK - Kiểm kê kho
# ============================================================
class InventoryCheck(db.Model):
    __tablename__ = 'inventory_checks'

    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    checked_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    system_quantity = db.Column(db.Integer, nullable=False)  # Số liệu trên hệ thống
    actual_quantity = db.Column(db.Integer, nullable=False)  # Số liệu thực tế
    difference = db.Column(db.Integer, nullable=False)  # Chênh lệch
    reason = db.Column(db.Text)  # Ghi chú lý do lệch
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def __repr__(self):
        return f'<InventoryCheck product={self.product_id} diff={self.difference}>'


# ============================================================
# 10. STOCK TRANSACTION - Lịch sử biến động kho (Thẻ kho)
# ============================================================
class StockTransaction(db.Model):
    __tablename__ = 'stock_transactions'

    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False, index=True)
    transaction_type = db.Column(db.String(20), nullable=False)
    # 'inbound', 'outbound', 'adjustment', 'initial'
    reference_code = db.Column(db.String(30))  # Mã phiếu liên quan (PN-xxx, PX-xxx)
    quantity_change = db.Column(db.Integer, nullable=False)  # +N (nhập) hoặc -N (xuất)
    quantity_after = db.Column(db.Integer, nullable=False)  # Tồn kho SAU giao dịch
    unit_price = db.Column(db.Float, default=0)
    notes = db.Column(db.Text)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), index=True)

    # Relationship
    user = db.relationship('User', backref='stock_transactions')

    TYPE_LABELS = {
        'inbound': 'Nhập kho',
        'outbound': 'Xuất kho',
        'adjustment': 'Điều chỉnh kiểm kê',
        'initial': 'Tồn đầu kỳ',
    }

    @property
    def type_label(self):
        return self.TYPE_LABELS.get(self.transaction_type, self.transaction_type)

    def __repr__(self):
        return f'<StockTransaction {self.transaction_type} product={self.product_id} qty={self.quantity_change}>'
