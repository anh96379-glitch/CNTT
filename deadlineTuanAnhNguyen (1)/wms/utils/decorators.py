"""
Decorators - Middleware phân quyền
===================================
"""

from functools import wraps
from flask import abort, flash, redirect, url_for
from flask_login import current_user


def admin_required(f):
    """Decorator: Chỉ cho phép Admin truy cập."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin:
            abort(403)
        return f(*args, **kwargs)
    return decorated_function


def active_user_required(f):
    """Decorator: Kiểm tra tài khoản còn hoạt động."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_active:
            flash('Tài khoản của bạn đã bị vô hiệu hóa.', 'danger')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function
