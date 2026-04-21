"""
Customers Routes - CRUD Khách hàng / Đại lý
=============================================
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask_login import login_required
from extensions import db
from models import Customer, OutboundOrder, Order
from utils.decorators import admin_required

customers_bp = Blueprint('customers', __name__, url_prefix='/customers')

CUSTOMER_TYPES = {
    'retail': 'Lẻ',
    'wholesale': 'Sỉ',
    'agent': 'Đại lý',
}


@customers_bp.route('/')
@login_required
def index():
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '').strip()

    query = Customer.query.filter_by(is_active=True)
    if search:
        query = query.filter(
            db.or_(
                Customer.name.ilike(f'%{search}%'),
                Customer.phone.ilike(f'%{search}%'),
                Customer.email.ilike(f'%{search}%')
            )
        )

    customers = query.order_by(Customer.name).paginate(
        page=page, per_page=current_app.config['ITEMS_PER_PAGE'], error_out=False
    )
    return render_template('customers/index.html',
                           customers=customers, search=search,
                           customer_types=CUSTOMER_TYPES)


@customers_bp.route('/create', methods=['GET', 'POST'])
@login_required
def create():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        if not name:
            flash('Tên khách hàng không được để trống.', 'warning')
            return redirect(url_for('customers.create'))

        customer = Customer(
            name=name,
            customer_type=request.form.get('customer_type', 'retail'),
            contact_person=request.form.get('contact_person', '').strip(),
            phone=request.form.get('phone', '').strip(),
            email=request.form.get('email', '').strip(),
            address=request.form.get('address', '').strip(),
            tax_code=request.form.get('tax_code', '').strip(),
            notes=request.form.get('notes', '').strip(),
        )
        db.session.add(customer)
        db.session.commit()
        flash(f'Đã thêm khách hàng "{name}".', 'success')
        return redirect(url_for('customers.index'))

    return render_template('customers/create.html', customer_types=CUSTOMER_TYPES)


@customers_bp.route('/<int:id>')
@login_required
def detail(id):
    customer = Customer.query.get_or_404(id)
    orders = Order.query.filter_by(customer_id=id)\
        .order_by(Order.created_at.desc()).limit(20).all()
    return render_template('customers/detail.html',
                           customer=customer, orders=orders,
                           customer_types=CUSTOMER_TYPES)


@customers_bp.route('/<int:id>/edit', methods=['GET', 'POST'])
@login_required
def edit(id):
    customer = Customer.query.get_or_404(id)

    if request.method == 'POST':
        customer.name = request.form.get('name', '').strip()
        customer.customer_type = request.form.get('customer_type', 'retail')
        customer.contact_person = request.form.get('contact_person', '').strip()
        customer.phone = request.form.get('phone', '').strip()
        customer.email = request.form.get('email', '').strip()
        customer.address = request.form.get('address', '').strip()
        customer.tax_code = request.form.get('tax_code', '').strip()
        customer.notes = request.form.get('notes', '').strip()
        db.session.commit()
        flash('Đã cập nhật khách hàng.', 'success')
        return redirect(url_for('customers.detail', id=id))

    return render_template('customers/edit.html',
                           customer=customer, customer_types=CUSTOMER_TYPES)


@customers_bp.route('/<int:id>/delete', methods=['POST'])
@login_required
@admin_required
def delete(id):
    customer = Customer.query.get_or_404(id)
    customer.is_active = False
    db.session.commit()
    flash(f'Đã xóa khách hàng "{customer.name}".', 'success')
    return redirect(url_for('customers.index'))
