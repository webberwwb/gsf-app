"""Merge orders and undo a merge from the audit snapshot. Callers commit."""
from flask import current_app

from constants.status_enums import OrderStatus
from models import db
from models.base import utc_now
from models.order import Order, OrderItem
from utils.order_audit import (
    EVENT_MERGE,
    EVENT_UNMERGE,
    active_items_for_order,
    fulfillment_snapshot,
    item_snapshot,
    record_order_audit,
)
from utils.order_item_pricing import combine_order_notes, order_item_fields_for_merge
from utils.order_lock import order_money_locked
from utils.order_totals import sync_order_pricing


class MergeError(Exception):
    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def perform_merge(
    order_ids,
    admin_user_id,
    keep_payment_method=None,
    keep_delivery_method=None,
    keep_address_id=None,
    keep_pickup_location=None,
    keep_notes=None,
    notes_action='combine',
):
    """Merge orders. Does not commit. Raises MergeError when the merge is refused."""
    orders = Order.query.filter(
        Order.id.in_(order_ids),
        Order.deleted_at.is_(None),
    ).all()

    if len(orders) < 2:
        raise MergeError('At least 2 orders are required to merge')
    if len(orders) != len(order_ids):
        raise MergeError('Some orders not found or already deleted', 404)

    if len({order.user_id for order in orders}) > 1:
        raise MergeError('Cannot merge orders from different users')
    if len({order.group_deal_id for order in orders}) > 1:
        raise MergeError('Cannot merge orders from different group deals')

    statuses = {order.status for order in orders}
    if OrderStatus.CANCELLED.value in statuses:
        raise MergeError('Cannot merge cancelled orders')
    if any(order_money_locked(order) for order in orders):
        raise MergeError('已付款、已完成或已取消的订单不能合并')

    orders.sort(key=lambda x: x.created_at)
    main_order = orders[0]
    orders_to_merge = orders[1:]

    original_orders = [fulfillment_snapshot(order) for order in orders]
    address_ids = list(dict.fromkeys(o.address_id for o in orders if o.address_id))
    if keep_delivery_method == 'delivery' and len(address_ids) > 1 and keep_address_id not in address_ids:
        raise MergeError('这些订单的配送地址不一致，请选择要保留的地址')

    merge_time = utc_now()
    main_items_before = [
        item_snapshot(i, main_order.order_number)
        for i in active_items_for_order(main_order.id)
    ]
    lines_to_copy = []
    for order in orders:
        for item in OrderItem.query.filter(
            OrderItem.order_id == order.id,
            OrderItem.active(),
        ).all():
            lines_to_copy.append((order, item))

    OrderItem.soft_delete_for_order(main_order.id, db.session)
    line_copies = []
    new_items = []
    for source_order, source_item in lines_to_copy:
        new_item = OrderItem(
            order_id=main_order.id,
            **order_item_fields_for_merge(source_item),
        )
        db.session.add(new_item)
        new_items.append(new_item)
        line_copies.append({
            'source_order_id': source_order.id,
            'source_order_number': source_order.order_number,
            'source_item_id': source_item.id,
            'source_snapshot': item_snapshot(source_item, source_order.order_number),
        })
    db.session.flush()
    for entry, new_item in zip(line_copies, new_items):
        entry['new_item_id'] = new_item.id
        entry['new_snapshot'] = item_snapshot(new_item, main_order.order_number)

    if keep_payment_method:
        main_order.payment_method = keep_payment_method
    if keep_delivery_method:
        main_order.delivery_method = keep_delivery_method

    pickup_locations = list(dict.fromkeys(
        o.pickup_location for o in orders if o.pickup_location
    ))
    if keep_delivery_method == 'delivery':
        if keep_address_id:
            main_order.address_id = keep_address_id
        elif len(address_ids) == 1:
            main_order.address_id = address_ids[0]
        main_order.pickup_location = None
    elif keep_delivery_method == 'pickup':
        main_order.address_id = None
        if keep_pickup_location:
            main_order.pickup_location = keep_pickup_location
        elif len(pickup_locations) == 1:
            main_order.pickup_location = pickup_locations[0]
    else:
        if keep_address_id:
            main_order.address_id = keep_address_id
        if keep_pickup_location:
            main_order.pickup_location = keep_pickup_location

    if notes_action == 'clear':
        main_order.notes = None
    elif notes_action == 'replace' and keep_notes is not None and str(keep_notes).strip():
        main_order.notes = str(keep_notes).strip()
    else:
        main_order.notes = combine_order_notes(orders)

    db.session.flush()
    sync_order_pricing(main_order)
    main_order.updated_at = utc_now()

    for order in orders_to_merge:
        order.deleted_at = merge_time
        order.merged_into_order_id = main_order.id
        order.merged_at = merge_time

    audit_payload = {
        'main_order_id': main_order.id,
        'main_order_number': main_order.order_number,
        'source_order_ids': [o.id for o in orders],
        'merged_away_order_ids': [o.id for o in orders_to_merge],
        'notes_action': notes_action,
        'main_items_before': main_items_before,
        'line_copies': line_copies,
        'original_orders': original_orders,
    }
    record_order_audit(
        main_order.id,
        EVENT_MERGE,
        audit_payload,
        actor_user_id=admin_user_id,
    )
    db.session.flush()

    merged_order_ids = [order.id for order in orders_to_merge]
    current_app.logger.info(
        f'Admin merged orders {merged_order_ids} into order {main_order.id} '
        f'for user {main_order.user_id}'
    )
    return {
        'main_order': main_order,
        'deleted_order_ids': merged_order_ids,
        'before_snapshot': audit_payload,
        'after_snapshot': {
            'main_order_id': main_order.id,
            'main_order_number': main_order.order_number,
            'merged_away_order_ids': merged_order_ids,
            'summary': f'已合并到 {main_order.order_number}',
        },
    }


def undo_merge(before_snapshot, actor_user_id=None):
    """Restore the survivor and clear soft-delete on the orders that were merged away."""
    if not isinstance(before_snapshot, dict):
        raise MergeError('合并快照缺失，无法撤销')
    main_id = before_snapshot.get('main_order_id')
    main_order = Order.query.get(main_id)
    if not main_order:
        raise MergeError('留下的订单不存在', 404)

    original_orders = before_snapshot.get('original_orders') or []
    survivor = next((row for row in original_orders if row.get('order_id') == main_id), None)
    if not survivor:
        raise MergeError('合并快照里没有留下的订单，无法撤销')

    OrderItem.soft_delete_for_order(main_order.id, db.session)
    restored_ids = [
        row.get('item_id') for row in (before_snapshot.get('main_items_before') or []) if row.get('item_id')
    ]
    if restored_ids:
        OrderItem.query.filter(OrderItem.id.in_(restored_ids)).update(
            {'deleted_at': None},
            synchronize_session=False,
        )

    main_order.payment_method = survivor.get('payment_method')
    main_order.delivery_method = survivor.get('delivery_method') or main_order.delivery_method
    main_order.pickup_location = survivor.get('pickup_location')
    main_order.address_id = survivor.get('address_id')
    main_order.notes = survivor.get('notes')
    if survivor.get('shipping_fee') is not None:
        main_order.shipping_fee = survivor.get('shipping_fee')
    main_order.updated_at = utc_now()

    for order_id in before_snapshot.get('merged_away_order_ids') or []:
        source = Order.query.get(order_id)
        if not source:
            continue
        source.deleted_at = None
        source.merged_into_order_id = None
        source.merged_at = None
        source.updated_at = utc_now()

    db.session.flush()
    sync_order_pricing(main_order, reprice_lines=False)
    record_order_audit(
        main_order.id,
        EVENT_UNMERGE,
        {
            'main_order_id': main_order.id,
            'main_order_number': main_order.order_number,
            'restored_order_ids': before_snapshot.get('merged_away_order_ids') or [],
        },
        actor_user_id=actor_user_id,
    )
    db.session.flush()
    return main_order
