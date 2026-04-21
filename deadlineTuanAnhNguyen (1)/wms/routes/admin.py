"""
Admin Routes - Quản lý nhân viên (Admin only)
===============================================
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask_login import login_required
from extensions import db
from models import User
from utils.decorators import admin_required

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')


@admin_bp.route('/users')
@login_required
@admin_required
def users():
    page = request.args.get('page', 1, type=int)
    all_users = User.query.order_by(User.role, User.full_name).paginate(
        page=page, per_page=current_app.config['ITEMS_PER_PAGE'], error_out=False
    )
    return render_template('admin/users.html', users=all_users)


@admin_bp.route('/users/create', methods=['GET', 'POST'])
@login_required
@admin_required
def user_create():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        full_name = request.form.get('full_name', '').strip()
        password = request.form.get('password', '')
        role = request.form.get('role', 'user')

        if not username or not email or not full_name or not password:
            flash('Vui lòng điền đầy đủ thông tin.', 'warning')
            return redirect(url_for('admin.user_create'))

        if User.query.filter_by(username=username).first():
            flash('Tên đăng nhập đã tồn tại.', 'danger')
            return redirect(url_for('admin.user_create'))

        if User.query.filter_by(email=email).first():
            flash('Email đã tồn tại.', 'danger')
            return redirect(url_for('admin.user_create'))

        if len(password) < 6:
            flash('Mật khẩu phải có ít nhất 6 ký tự.', 'warning')
            return redirect(url_for('admin.user_create'))

        user = User(
            username=username,
            email=email,
            full_name=full_name,
            phone=request.form.get('phone', '').strip(),
            role=role if role in ('admin', 'user') else 'user',
        )
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        flash(f'Đã tạo tài khoản "{username}".', 'success')
        return redirect(url_for('admin.users'))

    return render_template('admin/user_form.html', user=None)


@admin_bp.route('/users/<int:id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def user_edit(id):
    user = User.query.get_or_404(id)

    if request.method == 'POST':
        user.full_name = request.form.get('full_name', '').strip()
        user.email = request.form.get('email', '').strip()
        user.phone = request.form.get('phone', '').strip()
        user.role = request.form.get('role', 'user')
        if user.role not in ('admin', 'user'):
            user.role = 'user'

        new_password = request.form.get('password', '').strip()
        if new_password:
            if len(new_password) < 6:
                flash('Mật khẩu phải có ít nhất 6 ký tự.', 'warning')
                return redirect(url_for('admin.user_edit', id=id))
            user.set_password(new_password)

        db.session.commit()
        flash(f'Đã cập nhật tài khoản "{user.username}".', 'success')
        return redirect(url_for('admin.users'))

    return render_template('admin/user_form.html', user=user)


@admin_bp.route('/users/<int:id>/toggle', methods=['POST'])
@login_required
@admin_required
def user_toggle(id):
    """Kích hoạt / Vô hiệu hóa tài khoản"""
    user = User.query.get_or_404(id)
    user.is_active = not user.is_active
    db.session.commit()
    status = 'kích hoạt' if user.is_active else 'vô hiệu hóa'
    flash(f'Đã {status} tài khoản "{user.username}".', 'info')
    return redirect(url_for('admin.users'))


@admin_bp.route('/users/<int:id>/delete', methods=['POST'])
@login_required
@admin_required
def user_delete(id):
    user = User.query.get_or_404(id)
    if user.role == 'admin' and User.query.filter_by(role='admin', is_active=True).count() <= 1:
        flash('Không thể xóa Admin cuối cùng.', 'danger')
        return redirect(url_for('admin.users'))

    db.session.delete(user)
    db.session.commit()
    flash(f'Đã xóa tài khoản "{user.username}".', 'success')
    return redirect(url_for('admin.users'))
