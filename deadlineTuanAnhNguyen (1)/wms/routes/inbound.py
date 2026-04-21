"""
Inbound Routes - Phiếu nhập kho
==================================
Tạo phiếu nhập → thêm sản phẩm → hoàn tất (tự động cộng tồn kho)
"""

from datetime import datetime, timezone
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask_login import login_required, current_user
from extensions import db
from models import InboundOrder, InboundOrderItem, Product, Supplier, StockTransaction
from utils.helpers import generate_code

inbound_bp = Blueprint('inbound', __name__, url_prefix='/inbound')


@inbound_bp.route('/')
@login_required
def index():
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status', '')

    query = InboundOrder.query
    if status:
        query = query.filter_by(status=status)

    orders = query.order_by(InboundOrder.created_at.desc()).paginate(
        page=page, per_page=current_app.config['ITEMS_PER_PAGE'], error_out=False
    )
    return render_template('inbound/index.html', orders=orders, current_status=status)


@inbound_bp.route('/create', methods=['GET', 'POST'])
@login_required
def create():
    if request.method == 'POST':
        supplier_id = request.form.get('supplier_id', type=int)
        notes = request.form.get('notes', '').strip()

        if not supplier_id:
            flash('Vui lòng chọn nhà cung cấp.', 'warning')
            return redirect(url_for('inbound.create'))

        order = InboundOrder(
            code=generate_code('PN', InboundOrder),
            supplier_id=supplier_id,
            created_by=current_user.id,
            notes=notes,
        )
        db.session.add(order)
        db.session.commit()
        flash(f'Đã tạo phiếu nhập {order.code}. Hãy thêm sản phẩm.', 'success')
        return redirect(url_for('inbound.detail', id=order.id))

    suppliers = Supplier.query.filter_by(is_active=True).order_by(Supplier.name).all()
    return render_template('inbound/create.html', suppliers=suppliers)


@inbound_bp.route('/<int:id>')
@login_required
def detail(id):
    order = InboundOrder.query.get_or_404(id)
    items = order.items.all()
    products = Product.query.filter_by(is_active=True).order_by(Product.name).all()
    return render_template('inbound/detail.html', order=order, items=items, products=products)


@inbound_bp.route('/<int:id>/add-item', methods=['POST'])
@login_required
def add_item(id):
    order = InboundOrder.query.get_or_404(id)

    if order.status != 'pending':
        flash('Phiếu đã hoàn tất, không thể chỉnh sửa.', 'warning')
        return redirect(url_for('inbound.detail', id=id))

    product_id = request.form.get('product_id', type=int)
    quantity = request.form.get('quantity', 0, type=int)
    unit_price = request.form.get('unit_price', 0, type=float)

    if not product_id or quantity <= 0 or unit_price < 0:
        flash('Thông tin sản phẩm không hợp lệ.', 'warning')
        return redirect(url_for('inbound.detail', id=id))

    # Kiểm tra trùng sản phẩm trong phiếu
    existing = InboundOrderItem.query.filter_by(
        inbound_order_id=id, product_id=product_id
    ).first()

    if existing:
        existing.quantity += quantity
        existing.unit_price = unit_price
    else:
        item = InboundOrderItem(
            inbound_order_id=id,
            product_id=product_id,
            quantity=quantity,
            unit_price=unit_price,
        )
        db.session.add(item)

    order.calculate_total()
    db.session.commit()
    flash('Đã thêm sản phẩm vào phiếu nhập.', 'success')
    return redirect(url_for('inbound.detail', id=id))


@inbound_bp.route('/<int:id>/remove-item/<int:item_id>', methods=['POST'])
@login_required
def remove_item(id, item_id):
    order = InboundOrder.query.get_or_404(id)

    if order.status != 'pending':
        flash('Phiếu đã hoàn tất, không thể chỉnh sửa.', 'warning')
        return redirect(url_for('inbound.detail', id=id))

    item = InboundOrderItem.query.get_or_404(item_id)
    db.session.delete(item)
    order.calculate_total()
    db.session.commit()
    flash('Đã xóa sản phẩm khỏi phiếu.', 'success')
    return redirect(url_for('inbound.detail', id=id))


@inbound_bp.route('/<int:id>/complete', methods=['POST'])
@login_required
def complete(id):
    """Hoàn tất phiếu nhập → cộng tồn kho + ghi StockTransaction"""
    order = InboundOrder.query.get_or_404(id)

    if order.status != 'pending':
        flash('Phiếu này đã được xử lý.', 'warning')
        return redirect(url_for('inbound.detail', id=id))

    items = order.items.all()
    if not items:
        flash('Phiếu nhập chưa có sản phẩm nào.', 'warning')
        return redirect(url_for('inbound.detail', id=id))

    # Cộng tồn kho + ghi log
    for item in items:
        product = Product.query.get(item.product_id)
        product.quantity += item.quantity
        # Cập nhật giá nhập mới nhất
        product.cost_price = item.unit_price

        db.session.add(StockTransaction(
            product_id=product.id,
            transaction_type='inbound',
            reference_code=order.code,
            quantity_change=item.quantity,
            quantity_after=product.quantity,
            unit_price=item.unit_price,
            notes=f'Nhập kho từ phiếu {order.code}',
            created_by=current_user.id,
        ))

    order.status = 'completed'
    order.completed_at = datetime.now(timezone.utc)
    order.calculate_total()
    db.session.commit()

    flash(f'Phiếu nhập {order.code} đã hoàn tất. Tồn kho đã được cập nhật.', 'success')
    return redirect(url_for('inbound.detail', id=id))


@inbound_bp.route('/<int:id>/cancel', methods=['POST'])
@login_required
def cancel(id):
    order = InboundOrder.query.get_or_404(id)
    if order.status != 'pending':
        flash('Chỉ có thể hủy phiếu đang chờ.', 'warning')
    else:
        order.status = 'cancelled'
        db.session.commit()
        flash(f'Đã hủy phiếu nhập {order.code}.', 'info')
    return redirect(url_for('inbound.detail', id=id))
