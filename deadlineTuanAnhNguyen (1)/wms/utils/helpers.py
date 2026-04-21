"""
Helpers - Các hàm tiện ích dùng chung
=======================================
"""

from datetime import datetime, timezone


def generate_code(prefix, model_class):
    """
    Sinh mã phiếu tự động theo format: PREFIX-YYYYMMDD-NNN
    Ví dụ: PN-20250328-001, PX-20250328-002
    """
    today = datetime.now(timezone.utc).strftime('%Y%m%d')
    pattern = f'{prefix}-{today}-%'

    last = model_class.query.filter(
        model_class.code.like(pattern)
    ).order_by(model_class.id.desc()).first()

    if last:
        last_num = int(last.code.split('-')[-1])
        new_num = last_num + 1
    else:
        new_num = 1

    return f'{prefix}-{today}-{new_num:03d}'


def format_currency(value):
    """Format số tiền theo kiểu Việt Nam: 1.000.000 ₫"""
    if value is None:
        return '0 ₫'
    return f'{value:,.0f} ₫'.replace(',', '.')


def format_datetime(dt, fmt='%d/%m/%Y %H:%M'):
    """Format datetime cho hiển thị."""
    if dt is None:
        return ''
    return dt.strftime(fmt)
