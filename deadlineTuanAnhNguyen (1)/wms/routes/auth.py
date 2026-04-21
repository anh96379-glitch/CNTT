"""
Auth Routes - Đăng nhập, Đăng xuất, Đổi mật khẩu
====================================================
"""

from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from extensions import db
from models import User

auth_bp = Blueprint('auth', __name__, url_prefix='/auth')


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard.index'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        remember = request.form.get('remember') == 'on'

        user = User.query.filter_by(username=username).first()

        if user and user.check_password(password):
            if not user.is_active:
                flash('Tài khoản đã bị vô hiệu hóa. Liên hệ quản trị viên.', 'danger')
                return render_template('auth/login.html')

            login_user(user, remember=remember)
            flash(f'Chào mừng {user.full_name}!', 'success')

            next_page = request.args.get('next')
            return redirect(next_page or url_for('dashboard.index'))
        else:
            flash('Tên đăng nhập hoặc mật khẩu không đúng.', 'danger')

    return render_template('auth/login.html')


@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Đã đăng xuất thành công.', 'info')
    return redirect(url_for('auth.login'))


@auth_bp.route('/change-password', methods=['GET', 'POST'])
@login_required
def change_password():
    if request.method == 'POST':
        current_pw = request.form.get('current_password', '')
        new_pw = request.form.get('new_password', '')
        confirm_pw = request.form.get('confirm_password', '')

        if not current_user.check_password(current_pw):
            flash('Mật khẩu hiện tại không đúng.', 'danger')
        elif len(new_pw) < 6:
            flash('Mật khẩu mới phải có ít nhất 6 ký tự.', 'warning')
        elif new_pw != confirm_pw:
            flash('Xác nhận mật khẩu không khớp.', 'warning')
        else:
            current_user.set_password(new_pw)
            db.session.commit()
            flash('Đổi mật khẩu thành công!', 'success')
            return redirect(url_for('dashboard.index'))

    return render_template('auth/change_password.html')
