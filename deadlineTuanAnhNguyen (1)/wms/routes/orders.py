"""
Orders Routes - Đơn đặt hàng từ khách
========================================
Tạo đơn hàng → chuyển trạng thái → liên kết phiếu xuất kho.
"""

from datetime import datetime, timezone
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app, make_response
from flask_login import login_required, current_user
from extensions import db
from models import (Order, OrderItem, Product, Customer,
                    OutboundOrder, OutboundOrderItem, StockTransaction)
from utils.helpers import generate_code

orders_bp = Blueprint('orders', __name__, url_prefix='/orders')


@orders_bp.route('/')
@login_required
def index():
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status', '')

    query = Order.query
    if status:
        query = query.filter_by(status=status)

    orders = query.order_by(Order.created_at.desc()).paginate(
        page=page, per_page=current_app.config['ITEMS_PER_PAGE'], error_out=False
    )
    return render_template('orders/index.html', orders=orders, current_status=status)


@orders_bp.route('/create', methods=['GET', 'POST'])
@login_required
def create():
    if request.method == 'POST':
        customer_id = request.form.get('customer_id', type=int)
        notes = request.form.get('notes', '').strip()

        if not customer_id:
            flash('Vui lòng chọn khách hàng.', 'warning')
            return redirect(url_for('orders.create'))

        order = Order(
            code=generate_code('DH', Order),
            customer_id=customer_id,
            created_by=current_user.id,
            notes=notes,
        )
        db.session.add(order)
        db.session.commit()
        flash(f'Đã tạo đơn hàng {order.code}. Hãy thêm sản phẩm.', 'success')
        return redirect(url_for('orders.detail', id=order.id))

    customers = Customer.query.filter_by(is_active=True).order_by(Customer.name).all()
    return render_template('orders/create.html', customers=customers)


@orders_bp.route('/<int:id>')
@login_required
def detail(id):
    order = Order.query.get_or_404(id)
    items = order.items.all()
    products = Product.query.filter_by(is_active=True).order_by(Product.name).all()
    return render_template('orders/detail.html', order=order, items=items, products=products)


@orders_bp.route('/<int:id>/add-item', methods=['POST'])
@login_required
def add_item(id):
    order = Order.query.get_or_404(id)

    if order.status != 'pending':
        flash('Đơn hàng đã xử lý, không thể thêm sản phẩm.', 'warning')
        return redirect(url_for('orders.detail', id=id))

    product_id = request.form.get('product_id', type=int)
    quantity = request.form.get('quantity', 0, type=int)
    unit_price = request.form.get('unit_price', 0, type=float)

    if not product_id or quantity <= 0:
        flash('Thông tin không hợp lệ.', 'warning')
        return redirect(url_for('orders.detail', id=id))

    existing = OrderItem.query.filter_by(order_id=id, product_id=product_id).first()
    if existing:
        existing.quantity += quantity
        existing.unit_price = unit_price
    else:
        db.session.add(OrderItem(
            order_id=id,
            product_id=product_id,
            quantity=quantity,
            unit_price=unit_price,
        ))

    order.calculate_total()
    db.session.commit()
    flash('Đã thêm sản phẩm vào đơn hàng.', 'success')
    return redirect(url_for('orders.detail', id=id))


@orders_bp.route('/<int:id>/remove-item/<int:item_id>', methods=['POST'])
@login_required
def remove_item(id, item_id):
    order = Order.query.get_or_404(id)
    if order.status != 'pending':
        flash('Đơn hàng đã xử lý, không thể chỉnh sửa.', 'warning')
        return redirect(url_for('orders.detail', id=id))

    item = OrderItem.query.get_or_404(item_id)
    db.session.delete(item)
    order.calculate_total()
    db.session.commit()
    flash('Đã xóa sản phẩm khỏi đơn.', 'success')
    return redirect(url_for('orders.detail', id=id))


@orders_bp.route('/<int:id>/transition', methods=['POST'])
@login_required
def transition(id):
    """Chuyển trạng thái đơn hàng theo luồng"""
    order = Order.query.get_or_404(id)
    new_status = request.form.get('new_status', '')

    if not order.can_transition_to(new_status):
        flash(f'Không thể chuyển từ "{order.status_label}" sang "{Order.STATUS_LABELS.get(new_status, new_status)}".', 'danger')
        return redirect(url_for('orders.detail', id=id))

    items = order.items.all()

    # Khi chuyển sang "shipped": tự động tạo phiếu xuất kho
    if new_status == 'shipped':
        if not items:
            flash('Đơn hàng chưa có sản phẩm.', 'warning')
            return redirect(url_for('orders.detail', id=id))

        # Kiểm tra tồn kho
        for item in items:
            product = Product.query.get(item.product_id)
            if item.quantity > product.quantity:
                flash(f'Không đủ tồn kho cho "{product.name}"! '
                      f'Cần {item.quantity}, còn {product.quantity}.', 'danger')
                return redirect(url_for('orders.detail', id=id))

        # Tạo phiếu xuất kho liên kết
        outbound = OutboundOrder(
            code=generate_code('PX', OutboundOrder),
            customer_id=order.customer_id,
            created_by=current_user.id,
            status='completed',
            notes=f'Xuất kho tự động cho đơn hàng {order.code}',
            completed_at=datetime.now(timezone.utc),
        )
        db.session.add(outbound)
        db.session.flush()

        for item in items:
            product = Product.query.get(item.product_id)
            product.quantity -= item.quantity

            db.session.add(OutboundOrderItem(
                outbound_order_id=outbound.id,
                product_id=item.product_id,
                quantity=item.quantity,
                unit_price=item.unit_price,
            ))

            db.session.add(StockTransaction(
                product_id=product.id,
                transaction_type='outbound',
                reference_code=outbound.code,
                quantity_change=-item.quantity,
                quantity_after=product.quantity,
                unit_price=item.unit_price,
                notes=f'Xuất kho cho đơn hàng {order.code}',
                created_by=current_user.id,
            ))

        outbound.calculate_total()
        order.outbound_order_id = outbound.id

    order.status = new_status
    db.session.commit()
    flash(f'Đơn hàng {order.code} đã chuyển sang "{order.status_label}".', 'success')
    return redirect(url_for('orders.detail', id=id))


@orders_bp.route('/<int:id>/invoice')
@login_required
def invoice(id):
    """Xuất hóa đơn (trang in HTML)"""
    order = Order.query.get_or_404(id)
    items = order.items.all()
    return render_template('orders/invoice.html', order=order, items=items)
