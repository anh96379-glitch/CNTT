/* ===== WMS Main JavaScript ===== */

/**
 * Confirm delete action with SweetAlert-style modal
 */
function confirmDelete(formId, itemName) {
    if (confirm('Bạn có chắc chắn muốn xóa "' + itemName + '"?\nHành động này không thể hoàn tác.')) {
        document.getElementById(formId).submit();
    }
}

/**
 * Format number as VND currency
 */
function formatCurrency(value) {
    return new Intl.NumberFormat('vi-VN').format(value) + ' ₫';
}

/**
 * Auto-calculate subtotal in order forms
 * Call: updateSubtotal(quantityInput, priceInput, subtotalSpan)
 */
function updateSubtotal(qtyId, priceId, subtotalId) {
    var qty = parseFloat(document.getElementById(qtyId).value) || 0;
    var price = parseFloat(document.getElementById(priceId).value) || 0;
    var subtotal = qty * price;
    document.getElementById(subtotalId).textContent = formatCurrency(subtotal);
}

/**
 * Fetch product info via API and fill form fields
 */
function loadProductInfo(productId, priceFieldId, unitFieldId, stockFieldId) {
    if (!productId) return;
    fetch('/products/api/' + productId)
        .then(function(res) { return res.json(); })
        .then(function(data) {
            if (priceFieldId) {
                document.getElementById(priceFieldId).value = data.cost_price || 0;
            }
            if (unitFieldId) {
                document.getElementById(unitFieldId).textContent = data.unit || '';
            }
            if (stockFieldId) {
                document.getElementById(stockFieldId).textContent = 'Tồn: ' + data.quantity;
            }
        })
        .catch(function(err) { console.error('Load product error:', err); });
}

/**
 * Initialize all tooltips on page
 */
document.addEventListener('DOMContentLoaded', function() {
    var tooltips = document.querySelectorAll('[data-bs-toggle="tooltip"]');
    tooltips.forEach(function(el) {
        new bootstrap.Tooltip(el);
    });
});
