"""
Inventory Routes - Kiểm kê kho
================================
Điều chỉnh số lượng thực tế vs hệ thống, ghi chú lý do lệch.
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask_login import login_required, current_user
from extensions import db
from models import Product, InventoryCheck, StockTransaction

inventory_bp = Blueprint('inventory', __name__, url_prefix='/inventory')


@inventory_bp.route('/')
@login_required
def index():
    page = request.args.get('page', 1, type=int)
    checks = InventoryCheck.query.order_by(InventoryCheck.created_at.desc()).paginate(
        page=page, per_page=current_app.config['ITEMS_PER_PAGE'], error_out=False
    )
    return render_template('inventory/index.html', checks=checks)


@inventory_bp.route('/create', methods=['GET', 'POST'])
@login_required
def create():
    if request.method == 'POST':
        product_id = request.form.get('product_id', type=int)
        actual_quantity = request.form.get('actual_quantity', type=int)
        reason = request.form.get('reason', '').strip()

        if not product_id or actual_quantity is None:
            flash('Vui lòng chọn sản phẩm và nhập số lượng thực tế.', 'warning')
            return redirect(url_for('inventory.create'))

        product = Product.query.get_or_404(product_id)
        system_qty = product.quantity
        difference = actual_quantity - system_qty

        # Tạo bản ghi kiểm kê
        check = InventoryCheck(
            product_id=product_id,
            checked_by=current_user.id,
            system_quantity=system_qty,
            actual_quantity=actual_quantity,
            difference=difference,
            reason=reason,
        )
        db.session.add(check)

        # Điều chỉnh tồn kho nếu có chênh lệch
        if difference != 0:
            product.quantity = actual_quantity

            db.session.add(StockTransaction(
                product_id=product.id,
                transaction_type='adjustment',
                reference_code=f'KK-{check.id or "new"}',
                quantity_change=difference,
                quantity_after=actual_quantity,
                notes=f'Kiểm kê: Hệ thống={system_qty}, Thực tế={actual_quantity}. Lý do: {reason}',
                created_by=current_user.id,
            ))

        db.session.commit()

        if difference == 0:
            flash(f'Kiểm kê "{product.name}": Khớp chính xác!', 'success')
        else:
            direction = 'tăng' if difference > 0 else 'giảm'
            flash(f'Kiểm kê "{product.name}": Chênh lệch {difference:+d} ({direction}). '
                  f'Đã điều chỉnh tồn kho.', 'warning')

        return redirect(url_for('inventory.index'))

    products = Product.query.filter_by(is_active=True).order_by(Product.name).all()
    return render_template('inventory/create.html', products=products)


@inventory_bp.route('/<int:id>')
@login_required
def detail(id):
    check = InventoryCheck.query.get_or_404(id)
    return render_template('inventory/detail.html', check=check)
