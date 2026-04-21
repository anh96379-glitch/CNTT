"""
Seed Data - Tạo dữ liệu mẫu đầy đủ cho Dashboard
====================================================
Bao gồm: Users, Categories, Products, Suppliers, Customers,
          InboundOrders, OutboundOrders, Orders, StockTransactions, InventoryChecks
Dữ liệu trải 6 tháng (Oct 2025 → Mar 2026) để biểu đồ hiển thị đầy đủ.

Chạy: python seed.py
"""

from datetime import datetime, timezone
from app import app
from extensions import db
from models import (User, Category, Product, Supplier, Customer,
                    InboundOrder, InboundOrderItem,
                    OutboundOrder, OutboundOrderItem,
                    Order, OrderItem, StockTransaction, InventoryCheck)


def seed():
    with app.app_context():
        if User.query.first():
            print('Dữ liệu đã tồn tại. Bỏ qua seed.')
            return

        print('Đang tạo dữ liệu mẫu đầy đủ...')

        # Helper tạo datetime UTC
        def dt(y, m, d, h=10):
            return datetime(y, m, d, h, 0, 0, tzinfo=timezone.utc)

        # ===== 1. USERS =====
        admin = User(username='admin', email='admin@wms.vn',
                     full_name='Quản trị viên', phone='0901234567', role='admin')
        admin.set_password('admin123')

        nv1 = User(username='nhanvien1', email='nv1@wms.vn',
                   full_name='Nguyễn Văn An', phone='0912345678', role='user')
        nv1.set_password('123456')

        nv2 = User(username='nhanvien2', email='nv2@wms.vn',
                   full_name='Trần Thị Bình', phone='0923456789', role='user')
        nv2.set_password('123456')

        db.session.add_all([admin, nv1, nv2])

        # ===== 2. CATEGORIES =====
        cats = [
            Category(name='Điện tử', description='Thiết bị điện tử, linh kiện'),
            Category(name='Văn phòng phẩm', description='Bút, giấy, sổ sách'),
            Category(name='Gia dụng', description='Đồ gia dụng, nội thất nhỏ'),
            Category(name='Thực phẩm', description='Đồ ăn, thức uống đóng gói'),
            Category(name='Quần áo', description='Trang phục, phụ kiện thời trang'),
        ]
        db.session.add_all(cats)
        db.session.flush()

        # ===== 3. PRODUCTS (quantity=0, sẽ tính sau từ giao dịch) =====
        p = [
            Product(sku='DT-001', name='Chuột không dây Logitech M331', category_id=cats[0].id,
                    unit='Cái', cost_price=250000, sell_price=350000, quantity=0, min_quantity=20),
            Product(sku='DT-002', name='Bàn phím cơ Corsair K70', category_id=cats[0].id,
                    unit='Cái', cost_price=1800000, sell_price=2500000, quantity=0, min_quantity=10),
            Product(sku='DT-003', name='Tai nghe Sony WH-1000XM5', category_id=cats[0].id,
                    unit='Cái', cost_price=5500000, sell_price=7200000, quantity=0, min_quantity=5),
            Product(sku='VP-001', name='Bút bi Thiên Long TL-027', category_id=cats[1].id,
                    unit='Hộp', cost_price=35000, sell_price=48000, quantity=0, min_quantity=100),
            Product(sku='VP-002', name='Giấy A4 Double A 80gsm', category_id=cats[1].id,
                    unit='Ram', cost_price=68000, sell_price=85000, quantity=0, min_quantity=50),
            Product(sku='GD-001', name='Bình giữ nhiệt Inox 500ml', category_id=cats[2].id,
                    unit='Cái', cost_price=120000, sell_price=180000, quantity=0, min_quantity=15),
            Product(sku='GD-002', name='Nồi cơm điện Sharp 1.8L', category_id=cats[2].id,
                    unit='Cái', cost_price=650000, sell_price=890000, quantity=0, min_quantity=5),
            Product(sku='TP-001', name='Mì Hảo Hảo tôm chua cay', category_id=cats[3].id,
                    unit='Thùng', cost_price=85000, sell_price=110000, quantity=0, min_quantity=50),
            Product(sku='QA-001', name='Áo thun Cotton trắng', category_id=cats[4].id,
                    unit='Cái', cost_price=65000, sell_price=120000, quantity=0, min_quantity=20),
            Product(sku='QA-002', name='Quần jean nam Slim Fit', category_id=cats[4].id,
                    unit='Cái', cost_price=180000, sell_price=350000, quantity=0, min_quantity=15),
        ]
        db.session.add_all(p)

        # ===== 4. SUPPLIERS =====
        s = [
            Supplier(name='Công ty TNHH Thiên Long', contact_person='Nguyễn Minh Tâm',
                     phone='028-39301234', email='sales@thienlong.com.vn',
                     address='TP HCM', tax_code='0301234567'),
            Supplier(name='Đại lý phân phối Logitech VN', contact_person='Trần Quang Huy',
                     phone='028-38001122', email='contact@logitechvn.com',
                     address='Quận 1, TP HCM', tax_code='0302345678'),
            Supplier(name='Nhà phân phối Acecook VN', contact_person='Lê Thị Hương',
                     phone='028-37654321', email='order@acecook.com.vn',
                     address='Quận Tân Bình, TP HCM', tax_code='0303456789'),
        ]
        db.session.add_all(s)

        # ===== 5. CUSTOMERS =====
        c = [
            Customer(name='Siêu thị MiniMart Bình Thạnh', customer_type='wholesale',
                     contact_person='Phạm Văn Đức', phone='0934567890',
                     email='duc@minimart.vn', address='Quận Bình Thạnh, TP HCM'),
            Customer(name='Cửa hàng VPP Phú Nhuận', customer_type='retail',
                     contact_person='Hoàng Thị Lan', phone='0945678901',
                     email='lan@vpp.vn', address='Quận Phú Nhuận, TP HCM'),
            Customer(name='Đại lý Minh Phát - Đồng Nai', customer_type='agent',
                     contact_person='Đỗ Minh Phát', phone='0956789012',
                     email='phat@minhphat.vn', address='TP Biên Hòa, Đồng Nai'),
        ]
        db.session.add_all(c)
        db.session.flush()

        # =============================================================
        # 6. PHIẾU NHẬP KHO - 16 phiếu (Oct 2025 → Mar 2026)
        # =============================================================
        # Mỗi phiếu: (code, supplier, user, date, [(product, qty, cost_price), ...])
        inbound_specs = [
            # --- Tháng 10/2025 (tổng ~23.4M) ---
            {'code': 'PN-20251005-001', 'sup': s[1], 'user': nv1, 'date': dt(2025, 10, 5),
             'items': [(p[0], 30, 250000), (p[1], 5, 1800000)]},
            {'code': 'PN-20251018-002', 'sup': s[0], 'user': nv2, 'date': dt(2025, 10, 18),
             'items': [(p[3], 100, 35000), (p[4], 50, 68000)]},

            # --- Tháng 11/2025 (tổng ~31.85M) ---
            {'code': 'PN-20251103-001', 'sup': s[1], 'user': nv1, 'date': dt(2025, 11, 3),
             'items': [(p[2], 3, 5500000)]},
            {'code': 'PN-20251115-002', 'sup': s[2], 'user': nv2, 'date': dt(2025, 11, 15),
             'items': [(p[7], 100, 85000), (p[5], 30, 120000)]},
            {'code': 'PN-20251125-003', 'sup': s[0], 'user': nv1, 'date': dt(2025, 11, 25),
             'items': [(p[8], 50, 65000)]},

            # --- Tháng 12/2025 (tổng ~45.45M) ---
            {'code': 'PN-20251202-001', 'sup': s[1], 'user': nv2, 'date': dt(2025, 12, 2),
             'items': [(p[0], 20, 250000), (p[1], 8, 1800000)]},
            {'code': 'PN-20251210-002', 'sup': s[2], 'user': nv1, 'date': dt(2025, 12, 10),
             'items': [(p[7], 150, 85000), (p[6], 10, 650000)]},
            {'code': 'PN-20251220-003', 'sup': s[0], 'user': nv2, 'date': dt(2025, 12, 20),
             'items': [(p[4], 100, 68000)]},

            # --- Tháng 1/2026 (tổng ~21.4M) ---
            {'code': 'PN-20260108-001', 'sup': s[1], 'user': nv1, 'date': dt(2026, 1, 8),
             'items': [(p[0], 20, 250000), (p[2], 2, 5500000)]},
            {'code': 'PN-20260122-002', 'sup': s[0], 'user': nv2, 'date': dt(2026, 1, 22),
             'items': [(p[9], 30, 180000)]},

            # --- Tháng 2/2026 (tổng ~27.4M) ---
            {'code': 'PN-20260205-001', 'sup': s[1], 'user': nv1, 'date': dt(2026, 2, 5),
             'items': [(p[0], 30, 250000), (p[1], 5, 1800000)]},
            {'code': 'PN-20260218-002', 'sup': s[2], 'user': nv2, 'date': dt(2026, 2, 18),
             'items': [(p[7], 100, 85000)]},
            {'code': 'PN-20260225-003', 'sup': s[0], 'user': nv1, 'date': dt(2026, 2, 25),
             'items': [(p[5], 20, 120000)]},

            # --- Tháng 3/2026 (tổng ~14.89M) ---
            {'code': 'PN-20260305-001', 'sup': s[1], 'user': nv2, 'date': dt(2026, 3, 5),
             'items': [(p[0], 10, 250000), (p[2], 1, 5500000)]},
            {'code': 'PN-20260315-002', 'sup': s[0], 'user': nv1, 'date': dt(2026, 3, 15),
             'items': [(p[3], 50, 35000), (p[4], 30, 68000)]},
            {'code': 'PN-20260322-003', 'sup': s[2], 'user': nv2, 'date': dt(2026, 3, 22),
             'items': [(p[8], 20, 65000), (p[9], 10, 180000)]},
        ]

        all_events = []  # Để tạo StockTransaction

        for spec in inbound_specs:
            total = sum(qty * price for _, qty, price in spec['items'])
            order = InboundOrder(
                code=spec['code'], supplier_id=spec['sup'].id,
                created_by=spec['user'].id, status='completed',
                total_amount=total, notes='Nhập hàng định kỳ',
                created_at=spec['date'], completed_at=spec['date'],
            )
            db.session.add(order)
            db.session.flush()
            for prod, qty, price in spec['items']:
                db.session.add(InboundOrderItem(
                    inbound_order_id=order.id, product_id=prod.id,
                    quantity=qty, unit_price=price,
                ))
                all_events.append({
                    'date': spec['date'], 'type': 'inbound', 'ref': spec['code'],
                    'pid': prod.id, 'change': qty, 'price': price, 'uid': spec['user'].id,
                })

        # =============================================================
        # 7. PHIẾU XUẤT KHO - 11 phiếu (Oct 2025 → Mar 2026)
        # =============================================================
        outbound_specs = [
            # --- Tháng 10/2025 (tổng ~8.5M) ---
            {'code': 'PX-20251008-001', 'cust': c[0], 'user': nv1, 'date': dt(2025, 10, 8),
             'items': [(p[0], 10, 350000), (p[1], 2, 2500000)]},

            # --- Tháng 11/2025 (tổng ~12.65M) ---
            {'code': 'PX-20251110-001', 'cust': c[1], 'user': nv2, 'date': dt(2025, 11, 10),
             'items': [(p[3], 50, 48000), (p[4], 20, 85000)]},
            {'code': 'PX-20251122-002', 'cust': c[2], 'user': nv1, 'date': dt(2025, 11, 22),
             'items': [(p[0], 15, 350000), (p[7], 30, 110000)]},

            # --- Tháng 12/2025 (tổng ~27.15M) ---
            {'code': 'PX-20251205-001', 'cust': c[0], 'user': nv2, 'date': dt(2025, 12, 5),
             'items': [(p[0], 15, 350000), (p[1], 3, 2500000)]},
            {'code': 'PX-20251218-002', 'cust': c[2], 'user': nv1, 'date': dt(2025, 12, 18),
             'items': [(p[2], 2, 7200000)]},

            # --- Tháng 1/2026 (tổng ~12.24M) ---
            {'code': 'PX-20260112-001', 'cust': c[1], 'user': nv2, 'date': dt(2026, 1, 12),
             'items': [(p[3], 30, 48000), (p[5], 10, 180000)]},
            {'code': 'PX-20260125-002', 'cust': c[0], 'user': nv1, 'date': dt(2026, 1, 25),
             'items': [(p[0], 10, 350000), (p[7], 50, 110000)]},

            # --- Tháng 2/2026 (tổng ~19.1M) ---
            {'code': 'PX-20260208-001', 'cust': c[2], 'user': nv2, 'date': dt(2026, 2, 8),
             'items': [(p[0], 20, 350000), (p[6], 5, 890000)]},
            {'code': 'PX-20260220-002', 'cust': c[1], 'user': nv1, 'date': dt(2026, 2, 20),
             'items': [(p[8], 20, 120000), (p[9], 15, 350000)]},

            # --- Tháng 3/2026 (tổng ~13.25M) ---
            {'code': 'PX-20260305-001', 'cust': c[0], 'user': nv2, 'date': dt(2026, 3, 5, 14),
             'items': [(p[0], 10, 350000), (p[2], 1, 7200000)]},
            {'code': 'PX-20260318-001', 'cust': c[1], 'user': nv1, 'date': dt(2026, 3, 18),
             'items': [(p[4], 30, 85000)]},
        ]

        for spec in outbound_specs:
            total = sum(qty * price for _, qty, price in spec['items'])
            order = OutboundOrder(
                code=spec['code'], customer_id=spec['cust'].id,
                created_by=spec['user'].id, status='completed',
                total_amount=total, notes='Xuất hàng theo đơn',
                created_at=spec['date'], completed_at=spec['date'],
            )
            db.session.add(order)
            db.session.flush()
            for prod, qty, price in spec['items']:
                db.session.add(OutboundOrderItem(
                    outbound_order_id=order.id, product_id=prod.id,
                    quantity=qty, unit_price=price,
                ))
                all_events.append({
                    'date': spec['date'], 'type': 'outbound', 'ref': spec['code'],
                    'pid': prod.id, 'change': -qty, 'price': price, 'uid': spec['user'].id,
                })

        # =============================================================
        # 8. STOCK TRANSACTIONS (tự động tính từ phiếu nhập/xuất)
        # =============================================================
        all_events.sort(key=lambda e: e['date'])
        product_qty = {prod.id: 0 for prod in p}

        for ev in all_events:
            product_qty[ev['pid']] += ev['change']
            db.session.add(StockTransaction(
                product_id=ev['pid'],
                transaction_type=ev['type'],
                reference_code=ev['ref'],
                quantity_change=ev['change'],
                quantity_after=product_qty[ev['pid']],
                unit_price=ev['price'],
                created_by=ev['uid'],
                created_at=ev['date'],
            ))

        # Cập nhật tồn kho cuối cùng cho từng sản phẩm
        for prod in p:
            prod.quantity = product_qty[prod.id]

        # =============================================================
        # 9. ĐƠN HÀNG - 8 đơn (nhiều trạng thái khác nhau)
        # =============================================================
        order_specs = [
            {'code': 'DH-20260215-001', 'cust': c[0], 'user': nv1, 'status': 'completed',
             'date': dt(2026, 2, 15),
             'items': [(p[0], 5, 350000), (p[7], 10, 110000)]},
            {'code': 'DH-20260220-002', 'cust': c[1], 'user': nv2, 'status': 'completed',
             'date': dt(2026, 2, 20),
             'items': [(p[4], 20, 85000)]},
            {'code': 'DH-20260301-003', 'cust': c[2], 'user': nv1, 'status': 'completed',
             'date': dt(2026, 3, 1),
             'items': [(p[0], 5, 350000), (p[1], 2, 2500000)]},
            {'code': 'DH-20260310-004', 'cust': c[0], 'user': nv2, 'status': 'shipped',
             'date': dt(2026, 3, 10),
             'items': [(p[8], 30, 120000)]},
            {'code': 'DH-20260315-005', 'cust': c[1], 'user': nv1, 'status': 'processing',
             'date': dt(2026, 3, 15),
             'items': [(p[0], 10, 350000)]},
            {'code': 'DH-20260320-006', 'cust': c[2], 'user': nv2, 'status': 'pending',
             'date': dt(2026, 3, 20),
             'items': [(p[7], 20, 110000), (p[5], 5, 180000)]},
            {'code': 'DH-20260325-007', 'cust': c[0], 'user': nv1, 'status': 'pending',
             'date': dt(2026, 3, 25),
             'items': [(p[2], 2, 7200000)]},
            {'code': 'DH-20260318-008', 'cust': c[1], 'user': nv2, 'status': 'cancelled',
             'date': dt(2026, 3, 18),
             'items': [(p[9], 10, 350000)]},
        ]

        for spec in order_specs:
            total = sum(qty * price for _, qty, price in spec['items'])
            order = Order(
                code=spec['code'], customer_id=spec['cust'].id,
                created_by=spec['user'].id, status=spec['status'],
                total_amount=total, created_at=spec['date'],
            )
            db.session.add(order)
            db.session.flush()
            for prod, qty, price in spec['items']:
                db.session.add(OrderItem(
                    order_id=order.id, product_id=prod.id,
                    quantity=qty, unit_price=price,
                ))

        # =============================================================
        # 10. KIỂM KÊ KHO - 3 phiếu kiểm kê
        # =============================================================
        checks = [
            InventoryCheck(
                product_id=p[0].id, checked_by=nv2.id,
                system_quantity=32, actual_quantity=30, difference=-2,
                reason='Hao hụt khi vận chuyển nội bộ',
                created_at=dt(2026, 3, 20, 8)),
            InventoryCheck(
                product_id=p[3].id, checked_by=nv1.id,
                system_quantity=72, actual_quantity=70, difference=-2,
                reason='Hỏng trong quá trình lưu kho',
                created_at=dt(2026, 3, 20, 9)),
            InventoryCheck(
                product_id=p[7].id, checked_by=nv2.id,
                system_quantity=268, actual_quantity=270, difference=2,
                reason='Kiểm kê phát hiện thừa so với hệ thống',
                created_at=dt(2026, 3, 20, 10)),
        ]
        db.session.add_all(checks)

        db.session.commit()

        # In tóm tắt
        print('=' * 50)
        print('  TẠO DỮ LIỆU MẪU THÀNH CÔNG!')
        print('=' * 50)
        print('  - 3 Users (admin/admin123, nhanvien1/123456, nhanvien2/123456)')
        print('  - 5 Categories')
        print(f'  - 10 Products (tồn kho cuối:')
        for prod in p:
            low = ' ⚠ LOW' if prod.quantity <= prod.min_quantity else ''
            print(f'       {prod.sku}: {prod.quantity} {prod.unit}{low}')
        print('  )')
        print('  - 3 Suppliers')
        print('  - 3 Customers')
        print(f'  - {len(inbound_specs)} Phiếu nhập kho (Oct 2025 → Mar 2026)')
        print(f'  - {len(outbound_specs)} Phiếu xuất kho (Oct 2025 → Mar 2026)')
        print(f'  - {len(order_specs)} Đơn hàng (pending/processing/shipped/completed/cancelled)')
        print(f'  - {len(all_events)} Stock Transactions')
        print(f'  - {len(checks)} Inventory Checks')


if __name__ == '__main__':
    seed()
