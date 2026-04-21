"""
WMS - Warehouse Management System
===================================
Application Factory Pattern
"""

import os
from flask import Flask, redirect, url_for
from config import Config
from extensions import db, login_manager, migrate


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # Đảm bảo thư mục upload tồn tại
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    # Khởi tạo extensions
    db.init_app(app)
    login_manager.init_app(app)
    migrate.init_app(app, db)

    # User loader cho Flask-Login
    from models import User

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    # Đăng ký Jinja2 filters
    from utils.helpers import format_currency, format_datetime
    app.jinja_env.filters['currency'] = format_currency
    app.jinja_env.filters['datefmt'] = format_datetime

    # Context processor - biến toàn cục cho templates
    @app.context_processor
    def inject_globals():
        from models import Product
        low_stock_count = Product.query.filter(
            Product.quantity <= Product.min_quantity,
            Product.is_active == True
        ).count()
        return dict(low_stock_count=low_stock_count)

    # Đăng ký Blueprints
    from routes.auth import auth_bp
    from routes.dashboard import dashboard_bp
    from routes.products import products_bp
    from routes.suppliers import suppliers_bp
    from routes.customers import customers_bp
    from routes.inbound import inbound_bp
    from routes.outbound import outbound_bp
    from routes.inventory import inventory_bp
    from routes.orders import orders_bp
    from routes.reports import reports_bp
    from routes.admin import admin_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(products_bp)
    app.register_blueprint(suppliers_bp)
    app.register_blueprint(customers_bp)
    app.register_blueprint(inbound_bp)
    app.register_blueprint(outbound_bp)
    app.register_blueprint(inventory_bp)
    app.register_blueprint(orders_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(admin_bp)

    # Route gốc -> redirect về dashboard
    @app.route('/')
    def index():
        return redirect(url_for('dashboard.index'))

    # Error handlers
    @app.errorhandler(403)
    def forbidden(e):
        return render_error(403, 'Bạn không có quyền truy cập trang này.'), 403

    @app.errorhandler(404)
    def not_found(e):
        return render_error(404, 'Trang bạn tìm không tồn tại.'), 404

    @app.errorhandler(500)
    def server_error(e):
        return render_error(500, 'Lỗi hệ thống. Vui lòng thử lại sau.'), 500

    # Tạo DB tables khi khởi chạy lần đầu
    with app.app_context():
        db.create_all()

    return app


def render_error(code, message):
    from flask import render_template_string
    html = '''
    {% extends "base.html" %}
    {% block title %}Lỗi {{ code }}{% endblock %}
    {% block content %}
    <div class="d-flex align-items-center justify-content-center" style="min-height: 60vh;">
        <div class="text-center">
            <h1 class="display-1 fw-bold text-muted">{{ code }}</h1>
            <p class="fs-4 text-secondary">{{ message }}</p>
            <a href="/" class="btn btn-primary mt-3">
                <i class="fas fa-home me-2"></i>Về trang chủ
            </a>
        </div>
    </div>
    {% endblock %}
    '''
    return render_template_string(html, code=code, message=message)


# Entry point
app = create_app()

if __name__ == '__main__':
    app.run(debug=True, port=5500)
