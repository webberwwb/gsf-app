"""Soft-delete an order the same way the admin button does. Callers commit."""
from flask import current_app

from constants.status_enums import OrderStatus
from models.base import utc_now
from utils.stock_management import restore_stock


def soft_delete_order(order):
    if order.status != OrderStatus.CANCELLED.value:
        items_to_restore = [
            {'product_id': item.product_id, 'quantity': item.quantity}
            for item in order.items
        ]
        try:
            restore_stock(order.group_deal_id, items_to_restore)
            current_app.logger.info(
                f'Restored stock for deleted order {order.id} (order_number: {order.order_number})'
            )
        except Exception as e:
            current_app.logger.error(f'Failed to restore stock when deleting order {order.id}: {e}')
    order.deleted_at = utc_now()
    return order
