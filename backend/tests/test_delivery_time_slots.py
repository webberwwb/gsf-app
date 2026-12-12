"""Delivery time slots + draft/submit checkout."""
from datetime import datetime, timedelta

from constants.status_enums import OrderStatus, UserStatus
from models import db
from models.address import Address
from models.base import utc_now
from models.groupdeal import GroupDeal, GroupDealProduct
from models.order import Order
from models.product import Product
from models.user import AuthToken, User
from utils.delivery_time_slots import (
    DEFAULT_DELIVERY_TIME_SLOT,
    postal_fsa,
    resolve_delivery_time_slot,
    supports_afternoon_delivery,
)


def _user(phone='+15550002001'):
    user = User(phone=phone, nickname='顾客', status=UserStatus.ACTIVE.value, wechat='wx')
    db.session.add(user)
    db.session.flush()
    return user


def _headers(user):
    token = AuthToken(
        user_id=user.id,
        token=f'tok-slot-{user.id}',
        token_type='bearer',
        expires_at=utc_now() + timedelta(days=1),
    )
    db.session.add(token)
    db.session.flush()
    return {'Authorization': f'Bearer {token.token}'}


def _deal_product():
    deal = GroupDeal(
        title='团',
        order_start_date=datetime(2026, 1, 1),
        order_end_date=datetime(2026, 12, 31),
        pickup_date=datetime(2026, 6, 1),
        status='active',
    )
    db.session.add(deal)
    db.session.flush()
    product = Product(
        name='菜',
        pricing_type='per_item',
        pricing_data={'price': 10},
        is_active=True,
    )
    db.session.add(product)
    db.session.flush()
    db.session.add(GroupDealProduct(group_deal_id=deal.id, product_id=product.id, deal_stock_limit=50))
    db.session.flush()
    return deal, product


def _address(user, postal_code='M5A 1A1'):
    addr = Address(
        user_id=user.id,
        recipient_name='收件人',
        phone='4165550000',
        address_line1='1 King St',
        city='Toronto',
        postal_code=postal_code,
        is_default=True,
    )
    db.session.add(addr)
    db.session.flush()
    return addr


def test_postal_fsa_and_afternoon_allowlist():
    assert postal_fsa('m5a 1a1') == 'M5A'
    assert postal_fsa('L3P-2B3') == 'L3P'
    assert postal_fsa('') == ''
    assert supports_afternoon_delivery('M5A 1A1') is True
    assert supports_afternoon_delivery('L9T 1A1') is False
    slot, err = resolve_delivery_time_slot('afternoon', 'M5A 1A1', 'delivery')
    assert err is None and slot == 'afternoon'
    # Customer default: enforce FSA allowlist
    slot, err = resolve_delivery_time_slot('afternoon', 'L9T 1A1', 'delivery')
    assert err and slot is None
    # Admin: unrestricted
    slot, err = resolve_delivery_time_slot(
        'afternoon', 'L9T 1A1', 'delivery', enforce_fsa=False
    )
    assert err is None and slot == 'afternoon'
    slot, err = resolve_delivery_time_slot(None, 'L9T 1A1', 'delivery')
    assert err is None and slot == DEFAULT_DELIVERY_TIME_SLOT
    slot, err = resolve_delivery_time_slot('evening', 'M5A 1A1', 'pickup')
    assert err is None and slot is None


def test_draft_create_submit_with_slot(app, db_session):
    user = _user()
    deal, product = _deal_product()
    addr = _address(user, 'M5A 1A1')
    client = app.test_client()
    headers = _headers(user)

    created = client.post('/api/orders', headers=headers, json={
        'group_deal_id': deal.id,
        'draft': True,
        'items': [{'product_id': product.id, 'quantity': 1}],
    })
    assert created.status_code == 201, created.get_json()
    body = created.get_json()
    assert body['is_draft'] is True
    order_id = body['order']['id']
    assert body['order']['status'] == OrderStatus.DRAFT.value

    listed = client.get('/api/orders', headers=headers)
    assert listed.status_code == 200
    listed_ids = [o['id'] for o in listed.get_json()['orders']]
    assert order_id in listed_ids
    draft_row = next(o for o in listed.get_json()['orders'] if o['id'] == order_id)
    assert draft_row['status'] == OrderStatus.DRAFT.value

    draft_only = client.get('/api/orders?status=draft', headers=headers)
    assert draft_only.status_code == 200
    assert all(o['status'] == OrderStatus.DRAFT.value for o in draft_only.get_json()['orders'])
    assert order_id in [o['id'] for o in draft_only.get_json()['orders']]

    submitted = client.post(f'/api/orders/{order_id}/submit', headers=headers, json={
        'delivery_method': 'delivery',
        'address_id': addr.id,
        'payment_method': 'cash',
        'delivery_consent': True,
        'delivery_time_slot': 'afternoon',
    })
    assert submitted.status_code == 200, submitted.get_json()
    order = submitted.get_json()['order']
    assert order['status'] == OrderStatus.SUBMITTED.value
    assert order['delivery_time_slot'] == 'afternoon'
    assert order['delivery_method'] == 'delivery'


def test_afternoon_rejected_for_non_allowlisted_fsa(app, db_session):
    user = _user('+15550002002')
    deal, product = _deal_product()
    addr = _address(user, 'L9T 1A1')
    client = app.test_client()
    headers = _headers(user)

    created = client.post('/api/orders', headers=headers, json={
        'group_deal_id': deal.id,
        'draft': True,
        'items': [{'product_id': product.id, 'quantity': 1}],
    })
    order_id = created.get_json()['order']['id']

    submitted = client.post(f'/api/orders/{order_id}/submit', headers=headers, json={
        'delivery_method': 'delivery',
        'address_id': addr.id,
        'payment_method': 'cash',
        'delivery_consent': True,
        'delivery_time_slot': 'afternoon',
    })
    assert submitted.status_code == 400, submitted.get_json()
    assert '下午' in (submitted.get_json().get('error') or '')


def test_partial_patch_notes_does_not_clear_address(app, db_session):
    user = _user('+15550002003')
    deal, product = _deal_product()
    addr = _address(user, 'M5A 1A1')
    client = app.test_client()
    headers = _headers(user)

    created = client.post('/api/orders', headers=headers, json={
        'group_deal_id': deal.id,
        'draft': True,
        'items': [{'product_id': product.id, 'quantity': 1}],
    })
    order_id = created.get_json()['order']['id']
    client.post(f'/api/orders/{order_id}/submit', headers=headers, json={
        'delivery_method': 'delivery',
        'address_id': addr.id,
        'payment_method': 'cash',
        'delivery_consent': True,
        'delivery_time_slot': 'evening',
        'notes': '原备注',
    })

    patched = client.patch(f'/api/orders/{order_id}', headers=headers, json={
        'notes': '只改备注',
    })
    assert patched.status_code == 200, patched.get_json()
    order = patched.get_json()['order']
    assert order['notes'] == '只改备注'
    assert order['address_id'] == addr.id
    assert order['delivery_method'] == 'delivery'
    assert order['delivery_time_slot'] == 'evening'


def test_reuse_existing_draft_on_checkout_reentry(app, db_session):
    user = _user('+15550002004')
    deal, product = _deal_product()
    client = app.test_client()
    headers = _headers(user)
    payload = {
        'group_deal_id': deal.id,
        'draft': True,
        'items': [{'product_id': product.id, 'quantity': 1}],
    }
    first = client.post('/api/orders', headers=headers, json=payload)
    second = client.post('/api/orders', headers=headers, json=payload)
    assert first.status_code == 201
    assert second.status_code == 200
    assert first.get_json()['order']['id'] == second.get_json()['order']['id']
    drafts = Order.query.filter_by(
        user_id=user.id, group_deal_id=deal.id, status=OrderStatus.DRAFT.value
    ).count()
    assert drafts == 1
