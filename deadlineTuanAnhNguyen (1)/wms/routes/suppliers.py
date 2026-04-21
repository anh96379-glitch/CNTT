"""
Suppliers Routes - CRUD Nhà cung cấp
======================================
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask_login import login_required
from extensions import db
from models import Supplier, InboundOrder
from utils.decorators import admin_required

suppliers_bp = Blueprint('suppliers', __name__, url_prefix='/suppliers')


@suppliers_bp.route('/')
@login_required
def index():
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '').strip()

    query = Supplier.query.filter_by(is_active=True)
    if search:
        query = query.filter(
            db.or_(
                Supplier.name.ilike(f'%{search}%'),
                Supplier.phone.ilike(f'%{search}%'),
                Supplier.email.ilike(f'%{search}%')
            )
        )

    suppliers = query.order_by(Supplier.name).paginate(
        page=page, per_page=current_app.config['ITEMS_PER_PAGE'], error_out=False
    )
    return render_template('suppliers/index.html', suppliers=suppliers, search=search)


@suppliers_bp.route('/create', methods=['GET', 'POST'])
@login_required
def create():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        if not name:
            flash('Tên nhà cung cấp không được để trống.', 'warning')
            return redirect(url_for('suppliers.create'))

        supplier = Supplier(
            name=name,
            contact_person=request.form.get('contact_person', '').strip(),
            phone=request.form.get('phone', '').strip(),
            email=request.form.get('email', '').strip(),
            address=request.form.get('address', '').strip(),
            tax_code=request.form.get('tax_code', '').strip(),
            notes=request.form.get('notes', '').strip(),
        )
        db.session.add(supplier)
        db.session.commit()
        flash(f'Đã thêm nhà cung cấp "{name}".', 'success')
        return redirect(url_for('suppliers.index'))

    return render_template('suppliers/create.html')


@suppliers_bp.route('/<int:id>')
@login_required
def detail(id):
    supplier = Supplier.query.get_or_404(id)
    # Lịch sử giao dịch (phiếu nhập gần nhất)
    inbounds = InboundOrder.query.filter_by(supplier_id=id)\
        .order_by(InboundOrder.created_at.desc()).limit(20).all()
    return render_template('suppliers/detail.html', supplier=supplier, inbounds=inbounds)


@suppliers_bp.route('/<int:id>/edit', methods=['GET', 'POST'])
@login_required
def edit(id):
    supplier = Supplier.query.get_or_404(id)

    if request.method == 'POST':
        supplier.name = request.form.get('name', '').strip()
        supplier.contact_person = request.form.get('contact_person', '').strip()
        supplier.phone = request.form.get('phone', '').strip()
        supplier.email = request.form.get('email', '').strip()
        supplier.address = request.form.get('address', '').strip()
        supplier.tax_code = request.form.get('tax_code', '').strip()
        supplier.notes = request.form.get('notes', '').strip()
        db.session.commit()
        flash('Đã cập nhật nhà cung cấp.', 'success')
        return redirect(url_for('suppliers.detail', id=id))

    return render_template('suppliers/edit.html', supplier=supplier)


@suppliers_bp.route('/<int:id>/delete', methods=['POST'])
@login_required
@admin_required
def delete(id):
    supplier = Supplier.query.get_or_404(id)
    supplier.is_active = False
    db.session.commit()
    flash(f'Đã xóa nhà cung cấp "{supplier.name}".', 'success')
    return redirect(url_for('suppliers.index'))
