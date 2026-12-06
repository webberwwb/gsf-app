"""Tools the admin order agent can call. Writes record an AgentAction and do not commit."""
import json
from datetime import datetime

from sqlalchemy import func, or_

from models import db
from models.address import Address
from models.agent import AgentAction
from models.base import utc_now
from models.groupdeal import GroupDeal, GroupDealProduct
from models.order import Order
from models.product import Product
from utils.search_text import compact_like
from models.user import User
from services.order_delete import soft_delete_order
from services.order_merge import MergeError, perform_merge, undo_merge
from utils.order_audit import build_order_audit_trail
from utils.stock_management import (
    remaining_stock,
    reserved_qty_by_product,
    reserved_qty_by_variant,
    variant_caps,
)


def load_skills():
    from pathlib import Path
    folder = Path(__file__).resolve().parent / 'admin_agent_skills'
    parts = []
    for path in sorted(folder.glob('*.md')):
        parts.append(path.read_text(encoding='utf-8').strip())
    return (
        '你是谷语农庄管理后台的助手，用中文跟管理员说话，像店员，不像程序员。'
        '只根据工具返回的数据说话。写操作会立刻生效。'
        '对用户不要出现：接口、路径、请求方法、状态码、工具名、JSON、字段名。'
        '不要让用户选择用哪个接口。接口由你自己选、自己调用；调用失败就换一个办法，不要把失败细节念给用户。'
        '查商品、人、下单，优先把用户的原话交给 lookup_shop 和 place_order。它们会对照真实的选项、顾客和这一期团购。'
        '只有对上多条时才问用户。已经确认过的顾客、商品、团购在下一句里仍然有效。'
        '同一个名字对上多个商品或人时，用名称、价格、电话这些能看懂的信息列出来问是哪一个，不要报内部 id。'
        '只有一条对得上才能改。没找到就说没找到。'
        '合并、改库存、软删除可以在对话里撤销。\n\n'
        + '\n\n'.join(parts)
    )


def _compact(column):
    return func.replace(func.lower(func.coalesce(column, '')), ' ', '')


def _norm(value):
    return ''.join(str(value or '').lower().split())


def _record(ctx, action_type, target_type, target_id, before, after):
    action = AgentAction(
        thread_id=ctx['thread_id'],
        actor_user_id=ctx['actor_user_id'],
        action_type=action_type,
        target_type=target_type,
        target_id=target_id,
        before_snapshot=before,
        after_snapshot=after,
        user_text=(ctx.get('user_text') or '')[:500],
    )
    db.session.add(action)
    db.session.flush()
    ctx.setdefault('action_ids', []).append(action.id)
    return action


def _address_line(address):
    if not address:
        return None
    parts = [address.get('recipient_name'), address.get('address_line1'), address.get('city'), address.get('postal_code')]
    return ' '.join(p for p in parts if p)


def _product_on_deal(deal_product):
    product = deal_product.product
    if not product or product.deleted_at is not None:
        return None
    try:
        price = product.get_display_price()
    except Exception:
        price = None
    options = [
        {'id': variant.id, 'name': variant.name}
        for variant in product.get_active_variants()
    ]
    return {
        'id': product.id,
        'name': product.name,
        'price': price,
        'is_active': bool(product.is_active),
        'deal_stock_limit': deal_product.deal_stock_limit,
        'options': options,
    }


def list_recent_group_deals(_args, _ctx):
    from utils.deal_products import group_deal_products_by_deal, load_group_deal_products

    deals = (
        GroupDeal.query.filter(GroupDeal.deleted_at.is_(None))
        .order_by(GroupDeal.order_start_date.desc())
        .limit(5)
        .all()
    )
    grouped = group_deal_products_by_deal(load_group_deal_products([deal.id for deal in deals]))
    rows = []
    for deal in deals:
        products = [
            row for row in (_product_on_deal(item) for item in grouped.get(deal.id, []))
            if row
        ]
        rows.append({
            'id': deal.id,
            'title': deal.title,
            'status': deal.status,
            'order_start_date': deal.order_start_date.isoformat() if deal.order_start_date else None,
            'order_end_date': deal.order_end_date.isoformat() if deal.order_end_date else None,
            'pickup_date': deal.pickup_date.isoformat() if deal.pickup_date else None,
            'products': products,
        })
    title = rows[0]['title'] if rows else '没有团购'
    count = len(rows[0]['products']) if rows else 0
    return {
        'summary': f'最近团购：{title}，已有 {count} 个商品',
        'group_deals': rows,
    }


def search_people(args, _ctx):
    query = _norm(args.get('query'))
    if not query:
        return {'summary': '没有给出要搜的名字', 'people': []}
    like = f'%{query}%'
    user_match = or_(
        _compact(User.nickname).like(like),
        _compact(User.wechat).like(like),
        _compact(User.wechat_nickname).like(like),
        _compact(User.phone).like(like),
    )
    address_user_ids = [
        row[0] for row in db.session.query(Address.user_id).filter(_compact(Address.recipient_name).like(like)).limit(20).all()
    ]
    filters = [user_match]
    if address_user_ids:
        filters.append(User.id.in_(address_user_ids))
    users = User.query.filter(or_(*filters)).limit(8).all()
    people = []
    for user in users:
        recipients = [
            addr.recipient_name for addr in Address.query.filter_by(user_id=user.id).limit(3).all()
            if addr.recipient_name
        ]
        people.append({
            'user_id': user.id,
            'nickname': user.nickname,
            'wechat': user.wechat,
            'wechat_nickname': user.wechat_nickname,
            'phone': user.phone,
            'recipient_names': recipients,
        })
    return {
        'summary': f'找到 {len(people)} 个人',
        'people': people,
        'needs_choice': len(people) != 1,
        'ask_which_person': len(people) > 1,
    }


def _delivery_brief(order):
    address = order.address.to_dict() if order.address else None
    return {
        'delivery_method': order.delivery_method,
        'pickup_location': order.pickup_location,
        'shipping_fee': float(order.shipping_fee) if order.shipping_fee is not None else None,
        'address': _address_line(address),
        'notes': order.notes,
    }


def search_orders(args, _ctx):
    query = Order.query
    if args.get('user_id'):
        query = query.filter(Order.user_id == int(args['user_id']))
    if args.get('group_deal_id'):
        query = query.filter(Order.group_deal_id == int(args['group_deal_id']))
    if args.get('order_number'):
        query = query.filter(Order.order_number.like(f"%{str(args['order_number']).strip()}%"))
    if not args.get('include_merged'):
        query = query.filter(Order.deleted_at.is_(None))
    orders = query.order_by(Order.created_at.asc()).limit(20).all()
    rows = []
    for order in orders:
        rows.append({
            'order_id': order.id,
            'order_number': order.order_number,
            'user_id': order.user_id,
            'group_deal_id': order.group_deal_id,
            'status': order.status,
            'payment_method': order.payment_method,
            'merged_into_order_id': order.merged_into_order_id,
            'deleted': order.deleted_at is not None,
            **_delivery_brief(order),
        })
    return {'summary': f'{len(rows)} 张订单', 'orders': rows}


def _trim_original(row):
    address = row.get('address') if isinstance(row.get('address'), dict) else None
    items = []
    for item in row.get('items') or []:
        items.append({
            'product_name': item.get('product_name'),
            'variant_name': item.get('variant_name'),
            'quantity': item.get('quantity'),
        })
    return {
        'order_id': row.get('order_id'),
        'order_number': row.get('order_number'),
        'delivery_method': row.get('delivery_method'),
        'pickup_location': row.get('pickup_location'),
        'shipping_fee': row.get('shipping_fee'),
        'notes': row.get('notes'),
        'address': _address_line(address),
        'items': items,
    }


def get_merge_delivery_history(args, _ctx):
    order = Order.query.get(int(args.get('order_id') or 0))
    if not order:
        return {'summary': '订单不存在', 'error': '订单不存在'}
    target_id = order.merged_into_order_id or order.id
    trail = build_order_audit_trail(target_id)
    if not trail:
        return {'summary': '没有合并记录', 'original_orders': []}
    original = [_trim_original(row) for row in trail.get('original_orders') or []]
    survivor = Order.query.get(target_id)
    return {
        'summary': f'{len(original)} 张原订单的配送',
        'survivor_order_id': target_id,
        'survivor_order_number': survivor.order_number if survivor else None,
        'merged_into': trail.get('merged_into'),
        'original_orders': original,
    }


def _choice_rows(orders):
    payments = []
    deliveries = []
    addresses = []
    pickups = []
    for order in orders:
        if order.payment_method and order.payment_method not in payments:
            payments.append(order.payment_method)
        if order.delivery_method and order.delivery_method not in deliveries:
            deliveries.append(order.delivery_method)
        if order.address_id and not any(row['id'] == order.address_id for row in addresses):
            addresses.append({
                'id': order.address_id,
                'order_number': order.order_number,
                'address': _address_line(order.address.to_dict() if order.address else None),
            })
        if order.pickup_location and order.pickup_location not in pickups:
            pickups.append(order.pickup_location)
    conflicts = {}
    if len(payments) > 1:
        conflicts['payment_method'] = payments
    if len(deliveries) > 1:
        conflicts['delivery_method'] = deliveries
    if ('delivery' in deliveries or deliveries == ['delivery']) and len(addresses) > 1:
        conflicts['address'] = addresses
    if ('pickup' in deliveries or deliveries == ['pickup']) and len(pickups) > 1:
        conflicts['pickup_location'] = pickups
    return conflicts


def merge_orders(args, ctx):
    order_ids = [int(i) for i in (args.get('order_ids') or [])]
    orders = Order.query.filter(Order.id.in_(order_ids), Order.deleted_at.is_(None)).all() if order_ids else []
    conflicts = _choice_rows(orders)
    missing = []
    if 'payment_method' in conflicts and not args.get('keep_payment_method'):
        missing.append('keep_payment_method')
    if 'delivery_method' in conflicts and not args.get('keep_delivery_method'):
        missing.append('keep_delivery_method')
    if 'address' in conflicts and not args.get('keep_address_id'):
        missing.append('keep_address_id')
    if 'pickup_location' in conflicts and not args.get('keep_pickup_location'):
        missing.append('keep_pickup_location')
    if missing:
        return {
            'summary': '合并前需要选择保留哪一项',
            'needs_choice': True,
            'missing': missing,
            'conflicts': conflicts,
        }
    try:
        with db.session.begin_nested():
            result = perform_merge(
                order_ids,
                ctx['actor_user_id'],
                keep_payment_method=args.get('keep_payment_method'),
                keep_delivery_method=args.get('keep_delivery_method'),
                keep_address_id=args.get('keep_address_id'),
                keep_pickup_location=args.get('keep_pickup_location'),
                keep_notes=args.get('keep_notes'),
                notes_action=args.get('notes_action') or 'combine',
            )
    except MergeError as e:
        return {'summary': e.message, 'error': e.message}
    action = _record(
        ctx, 'merge', 'order', result['main_order'].id,
        result['before_snapshot'], result['after_snapshot'],
    )
    return {
        'summary': result['after_snapshot']['summary'],
        'action_id': action.id,
        'main_order_id': result['main_order'].id,
        'main_order_number': result['main_order'].order_number,
        'merged_away_order_ids': result['deleted_order_ids'],
    }


def _product_name(deal_product):
    product = Product.query.get(deal_product.product_id)
    return product.name if product else None


def _stock_row(deal_product):
    product_name = _product_name(deal_product)
    reserved = reserved_qty_by_product(deal_product.group_deal_id, [deal_product.product_id])
    held = reserved.get(deal_product.product_id, 0)
    caps = variant_caps(deal_product)
    variant_held = reserved_qty_by_variant(deal_product.group_deal_id, [deal_product.product_id])
    variants = []
    for variant_id, cap in caps.items():
        name = _variant_label(variant_id)
        used = variant_held.get((deal_product.product_id, variant_id), 0)
        variants.append({
            'variant_id': variant_id,
            'name': name,
            'cap': cap,
            'reserved': used,
            'remaining': remaining_stock(cap, used),
        })
    return {
        'group_deal_product_id': deal_product.id,
        'product_id': deal_product.product_id,
        'product_name': product_name,
        'cap': deal_product.deal_stock_limit,
        'reserved': held,
        'remaining': remaining_stock(deal_product.deal_stock_limit, held),
        'variants': variants,
    }


def _variant_label(variant_id):
    row = ProductVariant.query.get(int(variant_id))
    return row.name if row and row.name else str(variant_id)


def get_deal_stock(args, _ctx):
    deal_id = int(args.get('group_deal_id') or 0)
    query = GroupDealProduct.query.filter_by(group_deal_id=deal_id)
    if args.get('product_id'):
        query = query.filter_by(product_id=int(args['product_id']))
    rows = [_stock_row(row) for row in query.all()]
    name = _norm(args.get('product_name'))
    if name:
        rows = [row for row in rows if name in _norm(row.get('product_name'))]
    return {'summary': f'{len(rows)} 个商品库存', 'stock': rows}


def set_deal_stock(args, ctx):
    deal_id = int(args.get('group_deal_id') or 0)
    product_id = args.get('product_id')
    row = None
    if product_id:
        row = GroupDealProduct.query.filter_by(group_deal_id=deal_id, product_id=int(product_id)).first()
    elif args.get('product_name'):
        name = _norm(args.get('product_name'))
        matches = [
            candidate for candidate in GroupDealProduct.query.filter_by(group_deal_id=deal_id).all()
            if name and name in _norm(_product_name(candidate))
        ]
        if len(matches) != 1:
            return {'summary': '商品不唯一，请用 product_id', 'error': '商品不唯一或找不到', 'matches': len(matches)}
        row = matches[0]
    if not row:
        return {'summary': '这期团购里没有这个商品', 'error': '商品不在团购里'}
    if not args.get('set_product_cap') and not args.get('set_variant_cap'):
        return {'summary': '没有要改的上限', 'error': '没有要改的上限'}

    before = {
        'group_deal_product_id': row.id,
        'deal_stock_limit': row.deal_stock_limit,
        'variant_stock_limits': dict(row.variant_stock_limits or {}) if isinstance(row.variant_stock_limits, dict) else None,
    }
    if args.get('set_product_cap'):
        raw = args.get('deal_stock_limit')
        if raw is not None and int(raw) < 0:
            return {'summary': '上限不能是负数', 'error': '上限不能是负数'}
        row.deal_stock_limit = None if raw is None else int(raw)
    if args.get('set_variant_cap'):
        variant_id = str(int(args.get('variant_id')))
        limits = dict(before['variant_stock_limits'] or {})
        raw = args.get('variant_stock_limit')
        if raw is None:
            limits.pop(variant_id, None)
        else:
            limits[variant_id] = int(raw)
        row.variant_stock_limits = limits or None
    db.session.flush()
    after_row = _stock_row(row)
    after = {
        'group_deal_product_id': row.id,
        'deal_stock_limit': row.deal_stock_limit,
        'variant_stock_limits': row.variant_stock_limits,
        'summary': f'{after_row["product_name"]} 上限 {before["deal_stock_limit"]} → {row.deal_stock_limit}',
    }
    action = _record(ctx, 'stock', 'group_deal_product', row.id, before, after)
    return {'summary': after['summary'], 'action_id': action.id, 'stock': after_row}


def soft_delete_order_tool(args, ctx):
    order = Order.query.filter(Order.id == int(args.get('order_id') or 0), Order.deleted_at.is_(None)).first()
    if not order:
        return {'summary': '订单不存在或已经删除', 'error': '订单不存在或已经删除'}
    before = {'order_id': order.id, 'order_number': order.order_number, 'deleted_at': None}
    with db.session.begin_nested():
        soft_delete_order(order)
    after = {
        'order_id': order.id,
        'order_number': order.order_number,
        'deleted_at': order.deleted_at.isoformat() if order.deleted_at else None,
        'summary': f'已软删除 {order.order_number}',
    }
    action = _record(ctx, 'soft_delete', 'order', order.id, before, after)
    return {'summary': after['summary'], 'action_id': action.id, 'order_id': order.id, 'order_number': order.order_number}


def apply_undo(action, actor_user_id):
    if action.undone_at is not None or action.action_type == 'undo':
        raise MergeError('这笔已经撤销过了')
    before = action.before_snapshot if isinstance(action.before_snapshot, dict) else {}
    if action.action_type == 'merge':
        undo_merge(before, actor_user_id=actor_user_id)
        summary = f'已撤销合并 {before.get("main_order_number") or ""}'.strip()
    elif action.action_type == 'stock':
        row = GroupDealProduct.query.get(before.get('group_deal_product_id') or action.target_id)
        if not row:
            raise MergeError('库存行不存在', 404)
        row.deal_stock_limit = before.get('deal_stock_limit')
        row.variant_stock_limits = before.get('variant_stock_limits')
        summary = '已撤销库存修改'
    elif action.action_type == 'soft_delete':
        order = Order.query.get(before.get('order_id') or action.target_id)
        if not order:
            raise MergeError('订单不存在', 404)
        order.deleted_at = None
        order.updated_at = utc_now()
        summary = f'已恢复 {order.order_number}'
    else:
        raise MergeError('这种操作不能撤销')
    action.undone_at = utc_now()
    undo = AgentAction(
        thread_id=action.thread_id,
        actor_user_id=actor_user_id,
        action_type='undo',
        target_type=action.target_type,
        target_id=action.target_id,
        before_snapshot=action.after_snapshot,
        after_snapshot={'summary': summary, 'restored': before},
        user_text='撤销',
        undo_of_action_id=action.id,
    )
    db.session.add(undo)
    db.session.flush()
    return undo


def undo_action(args, ctx):
    action = AgentAction.query.get(int(args.get('action_id') or 0))
    if not action or action.thread_id != ctx['thread_id']:
        return {'summary': '找不到这笔操作', 'error': '找不到这笔操作'}
    try:
        with db.session.begin_nested():
            undo = apply_undo(action, ctx['actor_user_id'])
    except MergeError as e:
        return {'summary': e.message, 'error': e.message}
    ctx.setdefault('action_ids', []).append(undo.id)
    return {'summary': undo.after_snapshot.get('summary'), 'action_id': undo.id, 'undone_action_id': action.id}


def _list_too_wide(path, method, query):
    from services.admin_agent_spec import LIST_NARROW, LIST_QUERY

    if method != 'GET':
        return None
    needed = LIST_NARROW.get(path)
    if not needed:
        return None
    given = query if isinstance(query, dict) else {}
    if any(str(given.get(key) or '').strip() for key in needed):
        return None
    return {
        'summary': '先用 search 或筛选缩小，再从结果里挑。不要一次拉出全部。',
        'error': '先缩小范围',
        'filters': LIST_QUERY.get(path, []),
    }


def _admin_path(path):
    text = (path or '').strip().split('?', 1)[0]
    if not text.startswith('/'):
        text = '/' + text
    if not text.startswith('/api/'):
        text = '/api/admin' + text
    if not text.startswith('/api/admin/') or text.startswith('/api/admin/agent'):
        return None
    if '<' in text or '>' in text:
        return None
    return text


def _is_product_record(value):
    return isinstance(value, dict) and 'name' in value and 'pricing_type' in value and 'variants' in value


def _present_admin_payload(value):
    """Drop images and descriptions so a name search can see the whole catalog."""
    if isinstance(value, list):
        return [_present_admin_payload(item) for item in value]
    if not isinstance(value, dict):
        return value
    if _is_product_record(value):
        category = value.get('category') if isinstance(value.get('category'), dict) else {}
        options = []
        for variant in value.get('variants') or []:
            if isinstance(variant, dict) and variant.get('is_active', True) is not False and variant.get('name'):
                options.append({'id': variant.get('id'), 'name': variant.get('name')})
        card = {
            'id': value.get('id'),
            'name': value.get('name'),
            'price': value.get('price', value.get('display_price')),
            'pricing_type': value.get('pricing_type'),
            'is_active': value.get('is_active'),
            'category': category.get('name'),
            'options': options,
        }
        if 'deal_stock_limit' in value:
            card['deal_stock_limit'] = value.get('deal_stock_limit')
        return card
    return {key: _present_admin_payload(item) for key, item in value.items()}


def _trim_payload(value, depth=0):
    if isinstance(value, dict):
        trimmed = {}
        for index, (key, item) in enumerate(value.items()):
            if index >= 24:
                trimmed['_truncated'] = True
                break
            trimmed[key] = _trim_payload(item, depth + 1)
        return trimmed
    if isinstance(value, list):
        compact = bool(value) and all(isinstance(item, dict) and len(item) <= 8 for item in value[:3])
        limit = 200 if compact else 15
        items = [_trim_payload(item, depth + 1) for item in value[:limit]]
        if len(value) > limit:
            items.append({'_more': len(value) - limit})
        return items
    if isinstance(value, str) and len(value) > 400:
        return value[:400]
    return value


def describe_admin_endpoint(args, _ctx):
    from services.admin_agent_spec import describe_endpoint

    method = str(args.get('method') or 'GET').upper()
    if method not in ('GET', 'POST', 'PUT', 'PATCH', 'DELETE'):
        return {'summary': '不支持这个方法', 'error': '不支持这个方法'}
    return describe_endpoint(args.get('path'), method)


def list_admin_endpoints(args, _ctx):
    from flask import current_app

    query = _norm(args.get('query'))
    if not query:
        return {'summary': '请给关键词，例如商品、团购、订单', 'error': '缺少关键词'}
    hints = (
        ('products', '商品'),
        ('group-deals', '团购'),
        ('orders', '订单'),
        ('users', '用户'),
        ('categories', '分类'),
        ('addresses', '地址'),
        ('stock', '库存'),
        ('suppliers', '供应商'),
    )
    rows = []
    for rule in current_app.url_map.iter_rules():
        path = str(rule.rule)
        if not path.startswith('/api/admin/') or path.startswith('/api/admin/agent'):
            continue
        methods = sorted(method for method in rule.methods if method not in ('HEAD', 'OPTIONS'))
        view = current_app.view_functions.get(rule.endpoint)
        summary = ((view.__doc__ or '').strip().split('\n')[0][:120] if view else '')
        hint = ' '.join(label for key, label in hints if key in path)
        if query not in _norm(f'{path} {summary} {hint}'):
            continue
        rows.append({'methods': methods, 'path': path, 'summary': summary or hint})
    rows.sort(key=lambda row: (row['path'], ','.join(row['methods'])))
    shown = rows[:40]
    return {
        'summary': f'找到 {len(rows)} 个接口',
        'endpoints': shown,
        'truncated': len(rows) > len(shown),
    }


def call_admin_endpoint(args, ctx):
    from flask import current_app, request

    method = str(args.get('method') or 'GET').upper()
    path = _admin_path(args.get('path'))
    if method not in ('GET', 'POST', 'PUT', 'PATCH', 'DELETE'):
        return {'summary': '不支持这个方法', 'error': '不支持这个方法'}
    if not path:
        return {'summary': '只能调用管理后台接口，路径里的 id 要换成数字', 'error': '路径不对'}
    too_wide = _list_too_wide(path, method, args.get('query'))
    if too_wide:
        return too_wide
    db.session.commit()
    headers = {}
    auth = request.headers.get('Authorization')
    if auth:
        headers['Authorization'] = auth
    response = current_app.test_client().open(
        path,
        method=method,
        json=args.get('body') if method != 'GET' else None,
        query_string=args.get('query') or None,
        headers=headers,
    )
    data = response.get_json(silent=True)
    if data is None:
        data = {'raw': (response.get_data(as_text=True) or '')[:500]}
    data = _trim_payload(_present_admin_payload(data))
    if response.status_code >= 400:
        message = ''
        if isinstance(data, dict):
            message = data.get('message') or data.get('error') or ''
        summary = str(message)[:180] or '这一步没做成'
    elif method == 'GET':
        summary = '查到了'
    else:
        summary = '已经完成'
    result = {'summary': summary, 'status': response.status_code, 'data': data}
    if method == 'GET' and response.status_code < 400:
        result['needs_choice'] = (
            '如果用户说的名字对上了多条商品或人，用名称、价格、电话列给用户并停下来问是哪一个。'
            '不要报内部 id，不要让用户选接口。只有唯一一条才能继续改。'
        )
    if method != 'GET':
        _record(
            ctx,
            'admin_call',
            'endpoint',
            None,
            {'method': method, 'path': path, 'body': args.get('body'), 'query': args.get('query')},
            {'status': response.status_code, 'summary': summary},
        )
    return result


def _remember(ctx, **updates):
    facts = ctx.setdefault('facts', {})
    for key, value in updates.items():
        if value is not None:
            facts[key] = value


def _latest_deal():
    return (
        GroupDeal.query.filter(GroupDeal.deleted_at.is_(None))
        .order_by(GroupDeal.order_start_date.desc())
        .first()
    )


def _search_products(text, limit=8):
    needle = _norm(text)
    if not needle:
        return []
    return (
        Product.query.filter(
            Product.deleted_at.is_(None),
            compact_like(Product.name, needle),
        )
        .order_by(Product.sort_order.asc(), Product.id.asc())
        .limit(limit)
        .all()
    )


def _product_card(product, deal_id=None):
    options = [
        {'id': variant.id, 'name': variant.name}
        for variant in product.get_active_variants()
    ]
    try:
        price = product.get_display_price()
    except Exception:
        price = None
    on_deal = False
    if deal_id:
        on_deal = GroupDealProduct.query.filter_by(
            group_deal_id=deal_id, product_id=product.id
        ).first() is not None
    return {
        'id': product.id,
        'name': product.name,
        'price': price,
        'is_active': bool(product.is_active),
        'options': options,
        'on_latest_deal': on_deal,
    }


def _option_score(query, name):
    left = _norm(query)
    right = _norm(name)
    if not left or not right:
        return 0
    if left == right:
        return 1000
    if left in right or right in left:
        return 500 + min(len(left), len(right))
    best = 0
    for start in range(len(left)):
        for end in range(start + 2, len(left) + 1):
            if left[start:end] in right:
                best = max(best, end - start)
    return best


def _match_option(options, text):
    """Return (chosen, choices). choices is set when the user still needs to pick."""
    if not options:
        return None, None
    if not _norm(text):
        if len(options) == 1:
            return options[0], None
        return None, options
    scored = [( _option_score(text, option['name']), option) for option in options]
    scored = [row for row in scored if row[0] > 0]
    if not scored:
        return None, options
    scored.sort(key=lambda row: row[0], reverse=True)
    if len(scored) == 1 or scored[0][0] > scored[1][0]:
        return scored[0][1], None
    top = scored[0][0]
    return None, [option for score, option in scored if score == top]


def lookup_shop(args, ctx):
    query = str(args.get('query') or '').strip()
    if not query:
        return {'summary': '要查什么', 'error': '缺少内容'}
    deal = _latest_deal()
    products = [_product_card(product, deal.id if deal else None) for product in _search_products(query)]
    people = search_people({'query': query}, ctx).get('people') or []
    if len(products) == 1:
        _remember(ctx, product=products[0])
    if len(people) == 1:
        _remember(ctx, person=people[0])
    if deal:
        _remember(ctx, deal={'id': deal.id, 'title': deal.title, 'status': deal.status})
    parts = []
    if products:
        parts.append(f'{len(products)} 个商品')
    if people:
        parts.append(f'{len(people)} 个人')
    summary = '找到 ' + '、'.join(parts) if parts else f'没有找到「{query}」'
    return {
        'summary': summary,
        'products': products,
        'people': people,
        'latest_deal': {'id': deal.id, 'title': deal.title} if deal else None,
        'needs_choice': len(products) > 1 or len(people) > 1,
    }


def _one_person(args, ctx):
    if args.get('user_id'):
        user = User.query.get(int(args['user_id']))
        if not user:
            return None, {'summary': '没有这个顾客', 'error': '没有这个顾客'}
        person = {
            'user_id': user.id,
            'nickname': user.nickname,
            'wechat': user.wechat,
            'phone': user.phone,
        }
        return person, None
    text = str(args.get('person') or '').strip()
    if not text:
        remembered = (ctx.get('facts') or {}).get('person')
        if remembered and remembered.get('user_id'):
            return remembered, None
        return None, {'summary': '还不知道是哪位顾客', 'error': '缺少顾客'}
    found = search_people({'query': text}, ctx)
    people = found.get('people') or []
    if len(people) == 1:
        return people[0], None
    if not people:
        return None, {'summary': f'没有找到顾客「{text}」', 'error': '没有这个顾客', 'people': []}
    return None, {
        'summary': f'有 {len(people)} 位顾客对得上，要先确认是哪一位',
        'needs_choice': True,
        'people': people,
    }


def _one_product(args, ctx, deal_id):
    if args.get('product_id'):
        product = Product.query.get(int(args['product_id']))
        if not product or product.deleted_at is not None:
            return None, {'summary': '没有这个商品', 'error': '没有这个商品'}
        return product, None
    text = str(args.get('product') or '').strip()
    if not text:
        remembered = (ctx.get('facts') or {}).get('product') or {}
        if remembered.get('id'):
            product = Product.query.get(int(remembered['id']))
            if product and product.deleted_at is None:
                return product, None
        return None, {'summary': '还不知道是哪个商品', 'error': '缺少商品'}
    found = _search_products(text)
    if len(found) == 1:
        return found[0], None
    if not found:
        return None, {'summary': f'没有找到商品「{text}」', 'error': '没有这个商品', 'products': []}
    cards = [_product_card(product, deal_id) for product in found]
    return None, {
        'summary': f'有 {len(cards)} 个商品对得上，要先确认是哪一个',
        'needs_choice': True,
        'products': cards,
    }


def _one_deal(args, ctx):
    if args.get('group_deal_id'):
        deal = GroupDeal.query.filter(
            GroupDeal.id == int(args['group_deal_id']),
            GroupDeal.deleted_at.is_(None),
        ).first()
        if not deal:
            return None, {'summary': '没有这期团购', 'error': '没有这期团购'}
        return deal, None
    text = str(args.get('deal') or '').strip()
    if text and text not in ('最新', '最新团购'):
        deals = (
            GroupDeal.query.filter(
                GroupDeal.deleted_at.is_(None),
                compact_like(GroupDeal.title, _norm(text)),
            )
            .order_by(GroupDeal.order_start_date.desc())
            .limit(5)
            .all()
        )
        if len(deals) == 1:
            return deals[0], None
        if not deals:
            return None, {'summary': f'没有找到团购「{text}」', 'error': '没有这期团购'}
        return None, {
            'summary': '有多期团购对得上，要先确认是哪一期',
            'needs_choice': True,
            'group_deals': [{'id': deal.id, 'title': deal.title, 'status': deal.status} for deal in deals],
        }
    remembered = (ctx.get('facts') or {}).get('deal') or {}
    if remembered.get('id') and not text:
        deal = GroupDeal.query.filter(
            GroupDeal.id == int(remembered['id']),
            GroupDeal.deleted_at.is_(None),
        ).first()
        if deal:
            return deal, None
    deal = _latest_deal()
    if not deal:
        return None, {'summary': '还没有团购', 'error': '没有团购'}
    return deal, None


def place_order(args, ctx):
    """Resolve the customer, product, option, and deal from the user's words, then create the order."""
    from flask import current_app, request

    deal, deal_error = _one_deal(args, ctx)
    if deal_error:
        return deal_error
    person, person_error = _one_person(args, ctx)
    if person_error:
        _remember(ctx, deal={'id': deal.id, 'title': deal.title, 'status': deal.status})
        return person_error
    product, product_error = _one_product(args, ctx, deal.id)
    if product_error:
        _remember(
            ctx,
            deal={'id': deal.id, 'title': deal.title, 'status': deal.status},
            person=person,
        )
        return product_error

    options = [
        {'id': variant.id, 'name': variant.name}
        for variant in product.get_active_variants()
    ]
    option_text = args.get('option')
    remembered_option = (ctx.get('facts') or {}).get('option') or {}
    if not _norm(option_text) and remembered_option.get('id'):
        chosen = next((option for option in options if option['id'] == remembered_option['id']), None)
        option_choices = None if chosen else options
    else:
        chosen, option_choices = _match_option(options, option_text)
    card = _product_card(product, deal.id)
    _remember(
        ctx,
        deal={'id': deal.id, 'title': deal.title, 'status': deal.status},
        person=person,
        product=card,
        option=chosen,
    )
    if option_choices:
        names = '、'.join(option['name'] for option in option_choices)
        return {
            'summary': f'「{product.name}」要选一个：{names}',
            'needs_choice': True,
            'options': option_choices,
            'product': card,
        }
    on_deal = GroupDealProduct.query.filter_by(group_deal_id=deal.id, product_id=product.id).first()
    if not on_deal:
        return {
            'summary': f'「{deal.title}」里还没有「{product.name}」',
            'error': '这期没有这个商品',
            'product': card,
        }

    delivery = str(args.get('delivery_method') or 'pickup').strip() or 'pickup'
    quantity = int(args.get('quantity') or 1)
    item = {
        'product_id': product.id,
        'quantity': quantity,
        'pricing_type': product.pricing_type or 'per_item',
    }
    if chosen:
        item['variant_id'] = chosen['id']
    body = {
        'user_id': person['user_id'],
        'group_deal_id': deal.id,
        'delivery_method': delivery,
        'payment_method': args.get('payment_method') or 'cash',
        'items': [item],
        'notes': args.get('notes'),
    }
    if delivery == 'delivery':
        address_id = args.get('address_id')
        if not address_id:
            addresses = Address.query.filter_by(user_id=person['user_id']).all()
            if len(addresses) == 1:
                address_id = addresses[0].id
            elif not addresses:
                return {'summary': '这位顾客还没有收货地址', 'error': '没有地址', 'person': person}
            else:
                return {
                    'summary': '这位顾客有多个地址，要先确认送哪一个',
                    'needs_choice': True,
                    'addresses': [
                        {'id': row.id, 'address': _address_line(row.to_dict())}
                        for row in addresses
                    ],
                }
        body['address_id'] = int(address_id)
    else:
        body['pickup_location'] = 'markham'

    db.session.commit()
    headers = {}
    auth = request.headers.get('Authorization')
    if auth:
        headers['Authorization'] = auth
    response = current_app.test_client().open(
        '/api/admin/orders',
        method='POST',
        json=body,
        headers=headers,
    )
    data = response.get_json(silent=True) or {}
    if response.status_code >= 400:
        message = data.get('message') or data.get('error') or '订单没有下成功'
        return {'summary': str(message)[:180], 'error': str(message)[:180], 'status': response.status_code}
    order = data.get('order') or {}
    _remember(ctx, last_order={'id': order.get('id'), 'order_number': order.get('order_number')})
    option_name = chosen['name'] if chosen else ''
    summary = f'已给{person.get("nickname") or "这位顾客"}下单：{product.name}'
    if option_name:
        summary += f'，{option_name}'
    summary += f'，{quantity} 份，自提万锦' if delivery != 'delivery' else f'，{quantity} 份，配送'
    return {'summary': summary, 'status': response.status_code, 'order_number': order.get('order_number')}


TOOL_LABELS = {
    'list_recent_group_deals': '团购',
    'search_people': '用户',
    'search_orders': '订单',
    'get_merge_delivery_history': '合并记录',
    'merge_orders': '合并',
    'get_deal_stock': '库存',
    'set_deal_stock': '改库存',
    'soft_delete_order': '软删除',
    'undo_action': '撤销',
    'list_admin_endpoints': '接口',
    'describe_admin_endpoint': '字段',
    'call_admin_endpoint': '调用接口',
    'lookup_shop': '查找',
    'place_order': '下单',
}

HANDLERS = {
    'list_recent_group_deals': list_recent_group_deals,
    'search_people': search_people,
    'search_orders': search_orders,
    'get_merge_delivery_history': get_merge_delivery_history,
    'merge_orders': merge_orders,
    'get_deal_stock': get_deal_stock,
    'set_deal_stock': set_deal_stock,
    'soft_delete_order': soft_delete_order_tool,
    'undo_action': undo_action,
    'list_admin_endpoints': list_admin_endpoints,
    'describe_admin_endpoint': describe_admin_endpoint,
    'call_admin_endpoint': call_admin_endpoint,
    'lookup_shop': lookup_shop,
    'place_order': place_order,
}

TOOL_SCHEMAS = [
    {
        'type': 'function',
        'function': {
            'name': 'lookup_shop',
            'description': '按用户的原话查商品和顾客。商品结果带真实选项，并标明在不在最新一期。只对上一条时可以直接用。',
            'parameters': {
                'type': 'object',
                'properties': {'query': {'type': 'string'}},
                'required': ['query'],
            },
        },
    },
    {
        'type': 'function',
        'function': {
            'name': 'place_order',
            'description': '按用户的原话下单。person、product、option 用用户说的词，不要自己编 id。选项和自提点由这里对上。上一句已经确认的顾客、商品、团购可以不重复传。对上多条时不要下单，把返回的名称问用户。',
            'parameters': {
                'type': 'object',
                'properties': {
                    'person': {'type': 'string'},
                    'user_id': {'type': 'integer'},
                    'product': {'type': 'string'},
                    'product_id': {'type': 'integer'},
                    'option': {'type': 'string'},
                    'quantity': {'type': 'integer'},
                    'deal': {'type': 'string'},
                    'group_deal_id': {'type': 'integer'},
                    'delivery_method': {'type': 'string', 'enum': ['pickup', 'delivery']},
                    'address_id': {'type': 'integer'},
                    'payment_method': {'type': 'string'},
                    'notes': {'type': 'string'},
                },
            },
        },
    },
    {
        'type': 'function',
        'function': {
            'name': 'list_recent_group_deals',
            'description': '最近几期团购，按开始时间从新到旧，并带上每一期已经上架的商品。判断某商品在不在这一期，看这里的商品名单。',
            'parameters': {'type': 'object', 'properties': {}, 'additionalProperties': False},
        },
    },
    {
        'type': 'function',
        'function': {
            'name': 'search_people',
            'description': '按昵称、微信、电话或收货人找用户。',
            'parameters': {
                'type': 'object',
                'properties': {'query': {'type': 'string'}},
                'required': ['query'],
            },
        },
    },
    {
        'type': 'function',
        'function': {
            'name': 'search_orders',
            'description': '查订单。include_merged 为 true 时包含已被合并掉的订单。',
            'parameters': {
                'type': 'object',
                'properties': {
                    'user_id': {'type': 'integer'},
                    'group_deal_id': {'type': 'integer'},
                    'order_number': {'type': 'string'},
                    'include_merged': {'type': 'boolean'},
                },
            },
        },
    },
    {
        'type': 'function',
        'function': {
            'name': 'get_merge_delivery_history',
            'description': '看合并前每张订单的配送方式、地址、运费和备注。',
            'parameters': {
                'type': 'object',
                'properties': {'order_id': {'type': 'integer'}},
                'required': ['order_id'],
            },
        },
    },
    {
        'type': 'function',
        'function': {
            'name': 'merge_orders',
            'description': '合并同一用户、同一团购的订单。地址或支付方式不一致时先不要调用，问清楚再传 keep_*。',
            'parameters': {
                'type': 'object',
                'properties': {
                    'order_ids': {'type': 'array', 'items': {'type': 'integer'}},
                    'keep_payment_method': {'type': 'string'},
                    'keep_delivery_method': {'type': 'string'},
                    'keep_address_id': {'type': 'integer'},
                    'keep_pickup_location': {'type': 'string'},
                    'keep_notes': {'type': 'string'},
                    'notes_action': {'type': 'string', 'enum': ['combine', 'replace', 'clear']},
                },
                'required': ['order_ids'],
            },
        },
    },
    {
        'type': 'function',
        'function': {
            'name': 'get_deal_stock',
            'description': '看某期团购的库存上限、已占和剩余。',
            'parameters': {
                'type': 'object',
                'properties': {
                    'group_deal_id': {'type': 'integer'},
                    'product_id': {'type': 'integer'},
                    'product_name': {'type': 'string'},
                },
                'required': ['group_deal_id'],
            },
        },
    },
    {
        'type': 'function',
        'function': {
            'name': 'set_deal_stock',
            'description': '修改某期团购里一个商品的库存上限。set_product_cap 为 true 时才改商品上限，deal_stock_limit 为 null 表示不限。',
            'parameters': {
                'type': 'object',
                'properties': {
                    'group_deal_id': {'type': 'integer'},
                    'product_id': {'type': 'integer'},
                    'product_name': {'type': 'string'},
                    'set_product_cap': {'type': 'boolean'},
                    'deal_stock_limit': {'type': ['integer', 'null']},
                    'set_variant_cap': {'type': 'boolean'},
                    'variant_id': {'type': 'integer'},
                    'variant_stock_limit': {'type': ['integer', 'null']},
                },
                'required': ['group_deal_id'],
            },
        },
    },
    {
        'type': 'function',
        'function': {
            'name': 'soft_delete_order',
            'description': '软删除一张订单，不物理删除。',
            'parameters': {
                'type': 'object',
                'properties': {'order_id': {'type': 'integer'}},
                'required': ['order_id'],
            },
        },
    },
    {
        'type': 'function',
        'function': {
            'name': 'undo_action',
            'description': '按 action_id 撤销一笔合并、改库存或软删除。通过管理接口做的修改不能用这个撤销。',
            'parameters': {
                'type': 'object',
                'properties': {'action_id': {'type': 'integer'}},
                'required': ['action_id'],
            },
        },
    },
    {
        'type': 'function',
        'function': {
            'name': 'list_admin_endpoints',
            'description': '按关键词查找管理后台已有接口。找到后先 describe_admin_endpoint 看字段，再自己调用。不要把路径说给用户。',
            'parameters': {
                'type': 'object',
                'properties': {'query': {'type': 'string'}},
                'required': ['query'],
            },
        },
    },
    {
        'type': 'function',
        'function': {
            'name': 'describe_admin_endpoint',
            'description': '查看一个管理接口的请求字段：哪些必填、类型、可选值。写操作前先看这个，自己决定怎么填，不要问用户。',
            'parameters': {
                'type': 'object',
                'properties': {
                    'method': {'type': 'string', 'enum': ['GET', 'POST', 'PUT', 'PATCH', 'DELETE']},
                    'path': {'type': 'string'},
                },
                'required': ['method', 'path'],
            },
        },
    },
    {
        'type': 'function',
        'function': {
            'name': 'call_admin_endpoint',
            'description': '调用一个管理后台接口。查商品、人、订单、团购、供应商时，query 里先带 search 或筛选，不要拉全表。path 用具体路径。写操作会立刻生效。',
            'parameters': {
                'type': 'object',
                'properties': {
                    'method': {'type': 'string', 'enum': ['GET', 'POST', 'PUT', 'PATCH', 'DELETE']},
                    'path': {'type': 'string'},
                    'query': {'type': 'object'},
                    'body': {'type': 'object'},
                },
                'required': ['method', 'path'],
            },
        },
    },
]


def dispatch_tool(name, arguments, ctx):
    handler = HANDLERS.get(name)
    if not handler:
        payload = {'summary': '没有这个工具', 'error': 'unknown tool'}
    else:
        if isinstance(arguments, str):
            try:
                arguments = json.loads(arguments or '{}')
            except json.JSONDecodeError:
                arguments = {}
        arguments = arguments or {}
        payload = handler(arguments, ctx)
    text = json.dumps(payload, ensure_ascii=False, default=_json_default)
    if len(text) > 24000:
        text = text[:24000]
    return payload, text


def _json_default(value):
    if isinstance(value, datetime):
        return value.isoformat()
    raise TypeError(f'Unsupported {type(value)}')
