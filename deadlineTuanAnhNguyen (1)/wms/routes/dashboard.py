"""
Dashboard Routes - Tổng quan & Thống kê
=========================================
"""

from datetime import datetime, timezone, timedelta
from flask import Blueprint, render_template, jsonify
from flask_login import login_required
from sqlalchemy import func, extract
from extensions import db
from models import Product, InboundOrder, OutboundOrder, Order, StockTransaction

dashboard_bp = Blueprint('dashboard', __name__, url_prefix='/dashboard')


@dashboard_bp.route('/')
@login_required
def index():
    now = datetime.now(timezone.utc)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    # Thống kê tổng quan
    total_products = Product.query.filter_by(is_active=True).count()

    stock_value = db.session.query(
        func.sum(Product.quantity * Product.cost_price)
    ).filter(Product.is_active == True).scalar() or 0

    inbound_month = InboundOrder.query.filter(
        InboundOrder.created_at >= month_start,
        InboundOrder.status == 'completed'
    ).count()

    outbound_month = OutboundOrder.query.filter(
        OutboundOrder.created_at >= month_start,
        OutboundOrder.status == 'completed'
    ).count()

    inbound_value = db.session.query(func.sum(InboundOrder.total_amount)).filter(
        InboundOrder.created_at >= month_start,
        InboundOrder.status == 'completed'
    ).scalar() or 0

    outbound_value = db.session.query(func.sum(OutboundOrder.total_amount)).filter(
        OutboundOrder.created_at >= month_start,
        OutboundOrder.status == 'completed'
    ).scalar() or 0

    pending_orders = Order.query.filter(
        Order.status.in_(['pending', 'processing'])
    ).count()

    # Sản phẩm sắp hết hàng
    low_stock_products = Product.query.filter(
        Product.quantity <= Product.min_quantity,
        Product.is_active == True
    ).order_by(Product.quantity).limit(10).all()

    # Phiếu gần đây
    recent_inbounds = InboundOrder.query.order_by(
        InboundOrder.created_at.desc()
    ).limit(5).all()

    recent_outbounds = OutboundOrder.query.order_by(
        OutboundOrder.created_at.desc()
    ).limit(5).all()

    return render_template('dashboard/index.html',
                           total_products=total_products,
                           stock_value=stock_value,
                           inbound_month=inbound_month,
                           outbound_month=outbound_month,
                           inbound_value=inbound_value,
                           outbound_value=outbound_value,
                           pending_orders=pending_orders,
                           low_stock_products=low_stock_products,
                           recent_inbounds=recent_inbounds,
                           recent_outbounds=recent_outbounds)


@dashboard_bp.route('/chart-data')
@login_required
def chart_data():
    """API trả dữ liệu cho biểu đồ Chart.js (6 tháng gần nhất)"""
    now = datetime.now(timezone.utc)
    labels = []
    inbound_data = []
    outbound_data = []

    for i in range(5, -1, -1):
        # Tính tháng
        d = now - timedelta(days=i * 30)
        month = d.month
        year = d.year
        labels.append(f'T{month}/{year}')

        inv = db.session.query(func.sum(InboundOrder.total_amount)).filter(
            extract('month', InboundOrder.created_at) == month,
            extract('year', InboundOrder.created_at) == year,
            InboundOrder.status == 'completed'
        ).scalar() or 0

        outv = db.session.query(func.sum(OutboundOrder.total_amount)).filter(
            extract('month', OutboundOrder.created_at) == month,
            extract('year', OutboundOrder.created_at) == year,
            OutboundOrder.status == 'completed'
        ).scalar() or 0

        inbound_data.append(float(inv))
        outbound_data.append(float(outv))

    return jsonify({
        'labels': labels,
        'inbound': inbound_data,
        'outbound': outbound_data,
    })
