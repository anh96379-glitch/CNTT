"""
Outbound Routes - Phiếu xuất kho
===================================
Tạo phiếu xuất → thêm sản phẩm (kiểm tra tồn) → hoàn tất (trừ tồn kho)
"""

from datetime import datetime, timezone
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask_login import login_required, current_user
from extensions import db
from models import OutboundOrder, OutboundOrderItem, Product, Customer, StockTransaction
from utils.helpers import generate_code

outbound_bp = Blueprint('outbound', __name__, url_prefix='/outbound')


@outbound_bp.route('/')
@login_required
def index():
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status', '')

    query = OutboundOrder.query
    if status:
        query = query.filter_by(status=status)

    orders = query.order_by(OutboundOrder.created_at.desc()).paginate(
        page=page, per_page=current_app.config['ITEMS_PER_PAGE'], error_out=False
    )
    return render_template('outbound/index.html', orders=orders, current_status=status)


@outbound_bp.route('/create', methods=['GET', 'POST'])
@login_required
def create():
    if request.method == 'POST':
        customer_id = request.form.get('customer_id', type=int)
        notes = request.form.get('notes', '').strip()

        if not customer_id:
            flash('Vui lòng chọn khách hàng.', 'warning')
            return redirect(url_for('outbound.create'))

        order = OutboundOrder(
            code=generate_code('PX', OutboundOrder),
            customer_id=customer_id,
            created_by=current_user.id,
            notes=notes,
        )
        db.session.add(order)
        db.session.commit()
        flash(f'Đã tạo phiếu xuất {order.code}. Hãy thêm sản phẩm.', 'success')
        return redirect(url_for('outbound.detail', id=order.id))

    customers = Customer.query.filter_by(is_active=True).order_by(Customer.name).all()
    return render_template('outbound/create.html', customers=customers)


@outbound_bp.route('/<int:id>')
@login_required
def detail(id):
    order = OutboundOrder.query.get_or_404(id)
    items = order.items.all()
    products = Product.query.filter_by(is_active=True).order_by(Product.name).all()
    return render_template('outbound/detail.html', order=order, items=items, products=products)


@outbound_bp.route('/<int:id>/add-item', methods=['POST'])
@login_required
def add_item(id):
    order = OutboundOrder.query.get_or_404(id)

    if order.status != 'pending':
        flash('Phiếu đã hoàn tất, không thể chỉnh sửa.', 'warning')
        return redirect(url_for('outbound.detail', id=id))

    product_id = request.form.get('product_id', type=int)
    quantity = request.form.get('quantity', 0, type=int)
    unit_price = request.form.get('unit_price', 0, type=float)

    if not product_id or quantity <= 0 or unit_price < 0:
        flash('Thông tin sản phẩm không hợp lệ.', 'warning')
        return redirect(url_for('outbound.detail', id=id))

    # Kiểm tra tồn kho trước khi thêm
    product = Product.query.get(product_id)
    if not product:
        flash('Sản phẩm không tồn tại.', 'danger')
        return redirect(url_for('outbound.detail', id=id))

    # Tính tổng số lượng đã thêm cho sản phẩm này
    existing = OutboundOrderItem.query.filter_by(
        outbound_order_id=id, product_id=product_id
    ).first()
    total_in_order = existing.quantity if existing else 0

    if total_in_order + quantity > product.quantity:
        flash(f'Không đủ tồn kho! "{product.name}" hiện có {product.quantity}, '
              f'đã thêm {total_in_order} trong phiếu.', 'danger')
        return redirect(url_for('outbound.detail', id=id))

    if existing:
        existing.quantity += quantity
        existing.unit_price = unit_price
    else:
        item = OutboundOrderItem(
            outbound_order_id=id,
            product_id=product_id,
            quantity=quantity,
            unit_price=unit_price,
        )
        db.session.add(item)

    order.calculate_total()
    db.session.commit()
    flash('Đã thêm sản phẩm vào phiếu xuất.', 'success')
    return redirect(url_for('outbound.detail', id=id))


@outbound_bp.route('/<int:id>/remove-item/<int:item_id>', methods=['POST'])
@login_required
def remove_item(id, item_id):
    order = OutboundOrder.query.get_or_404(id)

    if order.status != 'pending':
        flash('Phiếu đã hoàn tất, không thể chỉnh sửa.', 'warning')
        return redirect(url_for('outbound.detail', id=id))

    item = OutboundOrderItem.query.get_or_404(item_id)
    db.session.delete(item)
    order.calculate_total()
    db.session.commit()
    flash('Đã xóa sản phẩm khỏi phiếu.', 'success')
    return redirect(url_for('outbound.detail', id=id))


@outbound_bp.route('/<int:id>/complete', methods=['POST'])
@login_required
def complete(id):
    """Hoàn tất phiếu xuất → trừ tồn kho + ghi StockTransaction"""
    order = OutboundOrder.query.get_or_404(id)

    if order.status != 'pending':
        flash('Phiếu này đã được xử lý.', 'warning')
        return redirect(url_for('outbound.detail', id=id))

    items = order.items.all()
    if not items:
        flash('Phiếu xuất chưa có sản phẩm nào.', 'warning')
        return redirect(url_for('outbound.detail', id=id))

    # Kiểm tra tồn kho lần cuối
    for item in items:
        product = Product.query.get(item.product_id)
        if item.quantity > product.quantity:
            flash(f'Không đủ tồn kho cho "{product.name}"! '
                  f'Cần {item.quantity}, hiện còn {product.quantity}.', 'danger')
            return redirect(url_for('outbound.detail', id=id))

    # Trừ tồn kho + ghi log
    for item in items:
        product = Product.query.get(item.product_id)
        product.quantity -= item.quantity

        db.session.add(StockTransaction(
            product_id=product.id,
            transaction_type='outbound',
            reference_code=order.code,
            quantity_change=-item.quantity,
            quantity_after=product.quantity,
            unit_price=item.unit_price,
            notes=f'Xuất kho theo phiếu {order.code}',
            created_by=current_user.id,
        ))

    order.status = 'completed'
    order.completed_at = datetime.now(timezone.utc)
    order.calculate_total()
    db.session.commit()

    flash(f'Phiếu xuất {order.code} đã hoàn tất. Tồn kho đã được trừ.', 'success')
    return redirect(url_for('outbound.detail', id=id))


@outbound_bp.route('/<int:id>/cancel', methods=['POST'])
@login_required
def cancel(id):
    order = OutboundOrder.query.get_or_404(id)
    if order.status != 'pending':
        flash('Chỉ có thể hủy phiếu đang chờ.', 'warning')
    else:
        order.status = 'cancelled'
        db.session.commit()
        flash(f'Đã hủy phiếu xuất {order.code}.', 'info')
    return redirect(url_for('outbound.detail', id=id))
