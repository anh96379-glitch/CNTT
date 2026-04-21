"""
Products Routes - CRUD Sản phẩm & Quản lý Danh mục
=====================================================
"""

import os
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from extensions import db
from models import Product, Category, StockTransaction
from utils.decorators import admin_required

products_bp = Blueprint('products', __name__, url_prefix='/products')

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


# ===== DANH MỤC (Categories) =====

@products_bp.route('/categories')
@login_required
def categories():
    cats = Category.query.order_by(Category.name).all()
    return render_template('products/categories.html', categories=cats)


@products_bp.route('/categories/add', methods=['POST'])
@login_required
def category_add():
    name = request.form.get('name', '').strip()
    desc = request.form.get('description', '').strip()

    if not name:
        flash('Tên danh mục không được để trống.', 'warning')
    elif Category.query.filter_by(name=name).first():
        flash('Danh mục này đã tồn tại.', 'warning')
    else:
        db.session.add(Category(name=name, description=desc))
        db.session.commit()
        flash(f'Đã thêm danh mục "{name}".', 'success')

    return redirect(url_for('products.categories'))


@products_bp.route('/categories/<int:id>/edit', methods=['POST'])
@login_required
def category_edit(id):
    cat = Category.query.get_or_404(id)
    name = request.form.get('name', '').strip()
    desc = request.form.get('description', '').strip()

    if not name:
        flash('Tên danh mục không được để trống.', 'warning')
    else:
        existing = Category.query.filter(Category.name == name, Category.id != id).first()
        if existing:
            flash('Tên danh mục đã tồn tại.', 'warning')
        else:
            cat.name = name
            cat.description = desc
            db.session.commit()
            flash('Đã cập nhật danh mục.', 'success')

    return redirect(url_for('products.categories'))


@products_bp.route('/categories/<int:id>/delete', methods=['POST'])
@login_required
@admin_required
def category_delete(id):
    cat = Category.query.get_or_404(id)
    if cat.products.count() > 0:
        flash('Không thể xóa danh mục đang có sản phẩm.', 'danger')
    else:
        db.session.delete(cat)
        db.session.commit()
        flash('Đã xóa danh mục.', 'success')
    return redirect(url_for('products.categories'))


# ===== SẢN PHẨM (Products) =====

@products_bp.route('/')
@login_required
def index():
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '').strip()
    category_id = request.args.get('category', 0, type=int)
    filter_type = request.args.get('filter', '')

    query = Product.query.filter_by(is_active=True)

    if search:
        query = query.filter(
            db.or_(
                Product.name.ilike(f'%{search}%'),
                Product.sku.ilike(f'%{search}%')
            )
        )

    if category_id:
        query = query.filter_by(category_id=category_id)

    if filter_type == 'low_stock':
        query = query.filter(Product.quantity <= Product.min_quantity)

    products = query.order_by(Product.name).paginate(
        page=page, per_page=current_app.config['ITEMS_PER_PAGE'], error_out=False
    )
    categories = Category.query.order_by(Category.name).all()

    return render_template('products/index.html',
                           products=products,
                           categories=categories,
                           search=search,
                           category_id=category_id,
                           filter_type=filter_type)


@products_bp.route('/create', methods=['GET', 'POST'])
@login_required
def create():
    if request.method == 'POST':
        sku = request.form.get('sku', '').strip()
        name = request.form.get('name', '').strip()

        if not sku or not name:
            flash('Mã SKU và Tên sản phẩm là bắt buộc.', 'warning')
            return redirect(url_for('products.create'))

        if Product.query.filter_by(sku=sku).first():
            flash(f'Mã SKU "{sku}" đã tồn tại.', 'danger')
            return redirect(url_for('products.create'))

        product = Product(
            sku=sku,
            name=name,
            category_id=request.form.get('category_id', type=int) or None,
            unit=request.form.get('unit', 'Cái').strip(),
            cost_price=request.form.get('cost_price', 0, type=float),
            sell_price=request.form.get('sell_price', 0, type=float),
            quantity=request.form.get('quantity', 0, type=int),
            min_quantity=request.form.get('min_quantity', 10, type=int),
            description=request.form.get('description', '').strip(),
        )

        # Upload image
        file = request.files.get('image')
        if file and file.filename and allowed_file(file.filename):
            filename = secure_filename(f'{sku}_{file.filename}')
            filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            product.image = f'uploads/{filename}'

        db.session.add(product)
        db.session.flush()

        # Ghi log tồn kho ban đầu
        if product.quantity > 0:
            db.session.add(StockTransaction(
                product_id=product.id,
                transaction_type='initial',
                reference_code='INIT',
                quantity_change=product.quantity,
                quantity_after=product.quantity,
                unit_price=product.cost_price,
                notes='Tồn kho ban đầu khi tạo sản phẩm',
                created_by=current_user.id
            ))

        db.session.commit()
        flash(f'Đã thêm sản phẩm "{name}" thành công.', 'success')
        return redirect(url_for('products.index'))

    categories = Category.query.order_by(Category.name).all()
    return render_template('products/create.html', categories=categories)


@products_bp.route('/<int:id>')
@login_required
def detail(id):
    product = Product.query.get_or_404(id)
    transactions = StockTransaction.query.filter_by(product_id=id)\
        .order_by(StockTransaction.created_at.desc()).limit(20).all()
    return render_template('products/detail.html', product=product, transactions=transactions)


@products_bp.route('/<int:id>/edit', methods=['GET', 'POST'])
@login_required
def edit(id):
    product = Product.query.get_or_404(id)

    if request.method == 'POST':
        product.name = request.form.get('name', '').strip()
        product.category_id = request.form.get('category_id', type=int) or None
        product.unit = request.form.get('unit', 'Cái').strip()
        product.cost_price = request.form.get('cost_price', 0, type=float)
        product.sell_price = request.form.get('sell_price', 0, type=float)
        product.min_quantity = request.form.get('min_quantity', 10, type=int)
        product.description = request.form.get('description', '').strip()

        file = request.files.get('image')
        if file and file.filename and allowed_file(file.filename):
            filename = secure_filename(f'{product.sku}_{file.filename}')
            filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            product.image = f'uploads/{filename}'

        db.session.commit()
        flash('Đã cập nhật sản phẩm.', 'success')
        return redirect(url_for('products.detail', id=id))

    categories = Category.query.order_by(Category.name).all()
    return render_template('products/edit.html', product=product, categories=categories)


@products_bp.route('/<int:id>/delete', methods=['POST'])
@login_required
@admin_required
def delete(id):
    product = Product.query.get_or_404(id)
    product.is_active = False  # Soft delete
    db.session.commit()
    flash(f'Đã xóa sản phẩm "{product.name}".', 'success')
    return redirect(url_for('products.index'))


# ===== API - Lấy thông tin sản phẩm (dùng cho AJAX) =====

@products_bp.route('/api/<int:id>')
@login_required
def api_detail(id):
    product = Product.query.get_or_404(id)
    return {
        'id': product.id,
        'sku': product.sku,
        'name': product.name,
        'unit': product.unit,
        'cost_price': product.cost_price,
        'sell_price': product.sell_price,
        'quantity': product.quantity,
    }
