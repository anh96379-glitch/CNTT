"""
Reports Routes - Báo cáo & Thẻ kho
=====================================
"""

from datetime import datetime, timezone
from flask import Blueprint, render_template, request, current_app
from flask_login import login_required
from sqlalchemy import func
from extensions import db
from models import Product, StockTransaction, InboundOrder, OutboundOrder

reports_bp = Blueprint('reports', __name__, url_prefix='/reports')


@reports_bp.route('/')
@login_required
def index():
    return render_template('reports/index.html')


@reports_bp.route('/stock-card')
@login_required
def stock_card():
    """Thẻ kho - Lịch sử biến động của 1 sản phẩm"""
    product_id = request.args.get('product_id', 0, type=int)
    page = request.args.get('page', 1, type=int)

    products = Product.query.filter_by(is_active=True).order_by(Product.name).all()
    product = None
    transactions = None

    if product_id:
        product = Product.query.get_or_404(product_id)
        transactions = StockTransaction.query.filter_by(product_id=product_id)\
            .order_by(StockTransaction.created_at.desc())\
            .paginate(page=page, per_page=30, error_out=False)

    return render_template('reports/stock_card.html',
                           products=products,
                           product=product,
                           transactions=transactions,
                           product_id=product_id)


@reports_bp.route('/inout')
@login_required
def inout_report():
    """Báo cáo xuất nhập tồn trong khoảng thời gian"""
    date_from = request.args.get('date_from', '')
    date_to = request.args.get('date_to', '')

    report_data = []

    if date_from and date_to:
        try:
            dt_from = datetime.strptime(date_from, '%Y-%m-%d').replace(tzinfo=timezone.utc)
            dt_to = datetime.strptime(date_to, '%Y-%m-%d').replace(
                hour=23, minute=59, second=59, tzinfo=timezone.utc
            )
        except ValueError:
            dt_from = dt_to = None

        if dt_from and dt_to:
            products = Product.query.filter_by(is_active=True).order_by(Product.name).all()

            for p in products:
                # Tổng nhập trong kỳ
                total_in = db.session.query(func.sum(StockTransaction.quantity_change)).filter(
                    StockTransaction.product_id == p.id,
                    StockTransaction.transaction_type == 'inbound',
                    StockTransaction.created_at >= dt_from,
                    StockTransaction.created_at <= dt_to,
                ).scalar() or 0

                # Tổng xuất trong kỳ
                total_out = db.session.query(func.sum(StockTransaction.quantity_change)).filter(
                    StockTransaction.product_id == p.id,
                    StockTransaction.transaction_type == 'outbound',
                    StockTransaction.created_at >= dt_from,
                    StockTransaction.created_at <= dt_to,
                ).scalar() or 0

                # Tổng điều chỉnh
                total_adj = db.session.query(func.sum(StockTransaction.quantity_change)).filter(
                    StockTransaction.product_id == p.id,
                    StockTransaction.transaction_type == 'adjustment',
                    StockTransaction.created_at >= dt_from,
                    StockTransaction.created_at <= dt_to,
                ).scalar() or 0

                report_data.append({
                    'product': p,
                    'total_in': int(total_in),
                    'total_out': abs(int(total_out)),
                    'total_adj': int(total_adj),
                    'current_stock': p.quantity,
                })

    return render_template('reports/inout.html',
                           report_data=report_data,
                           date_from=date_from,
                           date_to=date_to)
