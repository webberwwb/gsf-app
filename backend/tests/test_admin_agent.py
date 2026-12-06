"""Admin order agent: lookup, writes, undo, and thread history. No network."""
import io
from datetime import datetime, timedelta

from constants.status_enums import UserStatus
from models import db
from models.address import Address
from models.agent import AgentAction, AgentMessage, AgentThread
from models.base import utc_now
from models.groupdeal import GroupDeal, GroupDealProduct
from models.order import Order
from models.product import Product
from models.user import AuthToken, User, UserRole
from services.admin_agent_tools import HANDLERS


def _user(phone, nickname='顾客'):
    user = User(phone=phone, nickname=nickname, status=UserStatus.ACTIVE.value)
    db.session.add(user)
    db.session.flush()
    return user


def _admin(phone='+15550002001', email=None):
    user = _user(phone, '管理员')
    user.email = email
    db.session.add(UserRole(user_id=user.id, role='admin'))
    db.session.flush()
    return user


def _headers(user):
    token = AuthToken(
        user_id=user.id,
        token=f'tok-agent-{user.id}',
        token_type='bearer',
        expires_at=utc_now() + timedelta(days=1),
    )
    db.session.add(token)
    db.session.commit()
    return {'Authorization': f'Bearer {token.token}'}


def _deal(title='最新团购', start=None):
    deal = GroupDeal(
        title=title,
        order_start_date=start or datetime(2026, 6, 1),
        order_end_date=datetime(2026, 6, 8),
        pickup_date=datetime(2026, 6, 10),
        status='active',
    )
    db.session.add(deal)
    db.session.flush()
    return deal


def _address(user, recipient, line):
    address = Address(
        user_id=user.id,
        recipient_name=recipient,
        phone='4165550100',
        address_line1=line,
        city='Toronto',
        postal_code='M5V1A1',
        country='Canada',
    )
    db.session.add(address)
    db.session.flush()
    return address


def _order(user, deal, number, address, when, method='delivery'):
    order = Order(
        user_id=user.id,
        group_deal_id=deal.id,
        address_id=address.id if address else None,
        order_number=number,
        subtotal=10,
        tax=0,
        shipping_fee=5,
        total=15,
        delivery_method=method,
        payment_method='cash',
        status='submitted',
        created_at=when,
    )
    db.session.add(order)
    db.session.flush()
    return order


def _script(replies):
    calls = {'n': 0, 'messages': []}

    def complete(messages, tools):
        calls['messages'].append(messages)
        calls['n'] += 1
        step = replies[calls['n'] - 1]
        return step

    return complete, calls


def test_non_admin_cannot_open_a_thread(app, db_session, monkeypatch):
    user = _user('+15550002002')
    headers = _headers(user)
    response = app.test_client().post('/api/admin/agent/threads', headers=headers)
    assert response.status_code == 403


def test_thread_history_is_replayed_and_private(app, db_session, monkeypatch):
    admin = _admin(email='info@digitelf.com')
    other = _admin('+15550002003')
    headers = _headers(admin)
    other_headers = _headers(other)
    app.config['DEEPSEEK_API_KEY'] = 'test-key'
    complete, calls = _script([
        {'content': '找到了 Yong', 'tool_calls': []},
        {'content': '还是刚才那位', 'tool_calls': []},
    ])
    monkeypatch.setattr('services.admin_agent.complete_chat', complete)
    client = app.test_client()
    created = client.post('/api/admin/agent/threads', headers=headers)
    thread_id = created.get_json()['id']
    first = client.post(
        f'/api/admin/agent/threads/{thread_id}/messages',
        headers=headers,
        json={'content': '查 Yong hu'},
    )
    assert first.status_code == 200
    second = client.post(
        f'/api/admin/agent/threads/{thread_id}/messages',
        headers=headers,
        json={'content': '他的地址呢'},
    )
    assert second.status_code == 200
    sent = calls['messages'][1]
    assert any(item.get('content') == '找到了 Yong' for item in sent)
    hidden = client.get(f'/api/admin/agent/threads/{thread_id}', headers=other_headers)
    assert hidden.status_code == 403
    deleted = client.delete(f'/api/admin/agent/threads/{thread_id}', headers=headers)
    assert deleted.status_code == 200
    thread = AgentThread.query.get(thread_id)
    assert thread.deleted_at is not None
    assert AgentMessage.query.filter_by(thread_id=thread_id).count() == 4


def test_yong_lookup_returns_pre_merge_address(app, db_session, monkeypatch):
    admin = _admin('+15550002004', email='info@digitelf.com')
    customer = _user('+15550002005', nickname='顾客甲')
    deal = _deal()
    older = _deal('上一期', datetime(2026, 5, 1))
    home = _address(customer, 'Yong Hu', '1 Main St')
    other = _address(customer, 'Yong Hu', '9 Other Rd')
    first = _order(customer, deal, 'GSF-YONG-1', home, datetime(2026, 6, 2, 9, 0))
    second = _order(customer, deal, 'GSF-YONG-2', other, datetime(2026, 6, 2, 10, 0))
    db.session.commit()

    state = {'phase': 0}

    def complete(messages, tools):
        state['phase'] += 1
        if state['phase'] == 1:
            return {'content': '', 'tool_calls': [{'id': 'c1', 'name': 'list_recent_group_deals', 'arguments': '{}'}]}
        if state['phase'] == 2:
            return {'content': '', 'tool_calls': [{'id': 'c2', 'name': 'search_people', 'arguments': '{"query":"Yong hu"}'}]}
        if state['phase'] == 3:
            return {
                'content': '',
                'tool_calls': [{
                    'id': 'c3',
                    'name': 'search_orders',
                    'arguments': f'{{"user_id":{customer.id},"group_deal_id":{deal.id},"include_merged":true}}',
                }],
            }
        if state['phase'] == 4:
            return {
                'content': '',
                'tool_calls': [{
                    'id': 'c4',
                    'name': 'merge_orders',
                    'arguments': f'{{"order_ids":[{first.id},{second.id}],"keep_address_id":{other.id},"keep_delivery_method":"delivery"}}',
                }],
            }
        if state['phase'] == 5:
            return {
                'content': '',
                'tool_calls': [{'id': 'c5', 'name': 'get_merge_delivery_history', 'arguments': f'{{"order_id":{first.id}}}'}],
            }
        tool_text = messages[-1]['content']
        assert '1 Main St' in tool_text
        assert older.id != deal.id
        return {'content': '原订单送到 1 Main St，后来留在 9 Other Rd。', 'tool_calls': []}

    monkeypatch.setattr('services.admin_agent.complete_chat', complete)
    app.config['DEEPSEEK_API_KEY'] = 'test-key'
    headers = _headers(admin)
    client = app.test_client()
    thread_id = client.post('/api/admin/agent/threads', headers=headers).get_json()['id']
    response = client.post(
        f'/api/admin/agent/threads/{thread_id}/messages',
        headers=headers,
        json={'content': '查最新团购 Yong hu 合并前的配送'},
    )
    assert response.status_code == 200
    body = response.get_json()
    assert '1 Main St' in body['content']
    assert body['actions']
    first = Order.query.filter_by(order_number='GSF-YONG-1').one()
    second = Order.query.filter_by(order_number='GSF-YONG-2').one()
    assert second.deleted_at is not None
    assert second.merged_into_order_id == first.id
    assert '1 Main St' in first.address.address_line1 or first.address_id == other.id

    undo = client.post(f"/api/admin/agent/actions/{body['actions'][0]['id']}/undo", headers=headers)
    assert undo.status_code == 200
    db.session.expire_all()
    first = Order.query.filter_by(order_number='GSF-YONG-1').one()
    second = Order.query.filter_by(order_number='GSF-YONG-2').one()
    assert second.deleted_at is None
    assert second.merged_into_order_id is None
    assert first.address_id == home.id
    again = client.post(f"/api/admin/agent/actions/{body['actions'][0]['id']}/undo", headers=headers)
    assert again.status_code == 400


def test_stock_change_and_soft_delete_are_undoable(app, db_session, monkeypatch):
    admin = _admin('+15550002006', email='info@digitelf.com')
    customer = _user('+15550002007')
    deal = _deal()
    product = Product(name='菜', pricing_type='per_item', pricing_data={'price': 10}, is_active=True)
    db.session.add(product)
    db.session.flush()
    link = GroupDealProduct(group_deal_id=deal.id, product_id=product.id, deal_stock_limit=5)
    db.session.add(link)
    order = _order(customer, deal, 'GSF-DEL-1', None, datetime(2026, 6, 3), method='pickup')
    db.session.commit()
    headers = _headers(admin)
    app.config['DEEPSEEK_API_KEY'] = 'test-key'

    def complete(messages, tools):
        if not any(item.get('role') == 'tool' for item in messages):
            return {'content': '', 'tool_calls': [
                {'id': 's1', 'name': 'set_deal_stock', 'arguments': f'{{"group_deal_id":{deal.id},"product_id":{product.id},"set_product_cap":true,"deal_stock_limit":9}}'},
                {'id': 's2', 'name': 'soft_delete_order', 'arguments': f'{{"order_id":{order.id}}}'},
            ]}
        return {'content': '库存改成 9，订单已软删除。', 'tool_calls': []}

    monkeypatch.setattr('services.admin_agent.complete_chat', complete)
    client = app.test_client()
    thread_id = client.post('/api/admin/agent/threads', headers=headers).get_json()['id']
    response = client.post(
        f'/api/admin/agent/threads/{thread_id}/messages',
        headers=headers,
        json={'content': '把库存改成 9 并删除这张订单'},
    )
    assert response.status_code == 200
    db.session.expire_all()
    assert GroupDealProduct.query.get(link.id).deal_stock_limit == 9
    deleted = Order.query.get(order.id)
    assert deleted is not None
    assert deleted.deleted_at is not None
    assert 'delete_order' not in HANDLERS
    actions = {row['action_type']: row for row in response.get_json()['actions']}
    stock_undo = client.post(f"/api/admin/agent/actions/{actions['stock']['id']}/undo", headers=headers)
    delete_undo = client.post(f"/api/admin/agent/actions/{actions['soft_delete']['id']}/undo", headers=headers)
    assert stock_undo.status_code == 200
    assert delete_undo.status_code == 200
    db.session.expire_all()
    assert GroupDealProduct.query.get(link.id).deal_stock_limit == 5
    assert Order.query.get(order.id).deleted_at is None
    assert AgentAction.query.filter_by(action_type='undo').count() == 2


def test_transcribe_forwards_wav(app, db_session, monkeypatch):
    admin = _admin('+15550002009', email='info@digitelf.com')
    headers = _headers(admin)
    app.config['DEEPSEEK_API_KEY'] = 'test-key'
    captured = {}

    class FakeResponse:
        status_code = 200

        def json(self):
            return {'text': '查一下订单', 'duration_ms': 1000, 'request_id': 'x'}

    def fake_post(url, headers=None, files=None, timeout=None):
        captured['url'] = url
        captured['auth'] = headers['Authorization']
        captured['file'] = files['file'][1]
        return FakeResponse()

    monkeypatch.setattr('services.admin_agent.requests.post', fake_post)
    wav = b'RIFF' + (36).to_bytes(4, 'little') + b'WAVE' + b'\x00' * 32
    client = app.test_client()
    response = client.post(
        '/api/admin/agent/transcribe',
        headers=headers,
        data={'file': (io.BytesIO(wav), 'speech.wav')},
        content_type='multipart/form-data',
    )
    assert response.status_code == 200
    assert response.get_json()['text'] == '查一下订单'
    assert captured['url'].endswith('/v1/tools/asr')
    assert captured['auth'] == 'Bearer test-key'
    assert captured['file'] == wav


def test_agent_can_find_and_call_product_endpoint(app, db_session, monkeypatch):
    admin = _admin('+15550002010', email='info@digitelf.com')
    db.session.add(Product(name='黑毛猪', pricing_type='per_item', pricing_data={'price': 12}, is_active=True))
    db.session.commit()
    headers = _headers(admin)
    app.config['DEEPSEEK_API_KEY'] = 'test-key'
    state = {'n': 0}

    def fake(messages, _tools):
        state['n'] += 1
        if state['n'] == 1:
            return {
                'content': '',
                'tool_calls': [{'id': 'c1', 'name': 'list_admin_endpoints', 'arguments': {'query': '商品'}}],
            }
        if state['n'] == 2:
            listed = '\n'.join(message.get('content') or '' for message in messages if message.get('role') == 'tool')
            assert '/api/admin/products' in listed
            return {
                'content': '',
                'tool_calls': [{
                    'id': 'c2',
                    'name': 'call_admin_endpoint',
                    'arguments': {
                        'method': 'GET',
                        'path': '/api/admin/products',
                        'query': {'search': '黑毛猪'},
                    },
                }],
            }
        found = '\n'.join(message.get('content') or '' for message in messages if message.get('role') == 'tool')
        assert '黑毛猪' in found
        return {'content': '商品接口可以查到黑毛猪', 'tool_calls': []}

    monkeypatch.setattr('services.admin_agent.complete_chat', fake)
    client = app.test_client()
    thread_id = client.post('/api/admin/agent/threads', headers=headers).get_json()['id']
    response = client.post(
        f'/api/admin/agent/threads/{thread_id}/messages',
        headers=headers,
        json={'content': '把黑毛猪加到最新团购'},
    )
    assert response.status_code == 200
    body = response.get_json()
    assert '黑毛猪' in body['content']
    assert any(step['name'] == 'call_admin_endpoint' for step in body['tool_trace'])


def test_place_order_matches_flavor_words_to_the_real_option(app, db_session):
    from models.product_variant import ProductVariant
    from services.admin_agent_tools import _match_option, place_order

    chosen, choices = _match_option(
        [{'id': 1, 'name': '猪肉白菜'}, {'id': 2, 'name': '猪肉韭菜'}],
        '韭菜虾仁',
    )
    assert choices is None
    assert chosen['name'] == '猪肉韭菜'

    admin = _admin('+15550002020')
    customer = _user('+15550002021', 'Weibo')
    deal = _deal('冬至吃点好的')
    product = Product(
        name='黑毛猪饺子(韭菜虾仁/猪肉白菜)',
        pricing_type='per_item',
        pricing_data={'price': 29},
        is_active=True,
    )
    db.session.add(product)
    db.session.flush()
    db.session.add(ProductVariant(product_id=product.id, name='猪肉白菜', price_delta=0))
    db.session.add(ProductVariant(product_id=product.id, name='猪肉韭菜', price_delta=0))
    db.session.add(GroupDealProduct(group_deal_id=deal.id, product_id=product.id))
    db.session.commit()

    with app.test_request_context(headers=_headers(admin)):
        result = place_order({
            'person': 'Weibo',
            'product': '黑毛猪饺子',
            'option': '韭菜虾仁',
        }, {'facts': {}})

    assert '猪肉韭菜' in result['summary']
    order = Order.query.filter_by(user_id=customer.id).one()
    assert order.pickup_location == 'markham'
    assert order.group_deal_id == deal.id
    assert order.items[0].variant.name == '猪肉韭菜'


def test_recent_group_deal_includes_products_already_on_it(app, db_session):
    from services.admin_agent_tools import list_recent_group_deals

    deal = _deal('冬至吃点好的')
    product = Product(name='黑毛猪排骨', pricing_type='per_item', pricing_data={'price': 18}, is_active=True)
    db.session.add(product)
    db.session.flush()
    db.session.add(GroupDealProduct(group_deal_id=deal.id, product_id=product.id, deal_stock_limit=4))
    db.session.commit()

    result = list_recent_group_deals({}, {})
    products = result['group_deals'][0]['products']
    assert result['group_deals'][0]['title'] == '冬至吃点好的'
    assert products[0]['name'] == '黑毛猪排骨'
    assert products[0]['deal_stock_limit'] == 4
    assert '已有 1 个商品' in result['summary']


def test_list_search_narrows_before_the_agent_picks(app, db_session):
    from models.product_category import ProductCategory
    from services.admin_agent_spec import describe_endpoint
    from services.admin_agent_tools import call_admin_endpoint

    admin = _admin('+15550002011', email='info@digitelf.com')
    category = ProductCategory(name='猪肉', sort_order=1)
    db.session.add(category)
    db.session.flush()
    db.session.add(Product(
        name='黑毛猪排骨', category_id=category.id, pricing_type='per_item',
        pricing_data={'price': 18}, is_active=True,
    ))
    db.session.add(Product(
        name='两年老鹅', pricing_type='per_item', pricing_data={'price': 40}, is_active=True,
    ))
    buyer = _user('+15550002012', '其他')
    buyer.wechat_nickname = '黑毛猪粉丝'
    recipient = _user('+15550002013', '路人')
    _address(recipient, '王小猪', '1 King St')
    deal = _deal('冬至吃点好的')
    _deal('老鹅专场')
    _order(buyer, deal, 'GSF-HEI-1', _address(buyer, '其他', '2 King St'), datetime(2026, 6, 2))
    db.session.commit()
    headers = _headers(admin)
    client = app.test_client()

    products = client.get('/api/admin/products?search=黑毛猪', headers=headers).get_json()['products']
    assert [row['name'] for row in products] == ['黑毛猪排骨']
    by_category = client.get('/api/admin/products?search=猪肉', headers=headers).get_json()['products']
    assert [row['name'] for row in by_category] == ['黑毛猪排骨']

    users = client.get('/api/admin/users?search=黑毛猪粉丝', headers=headers).get_json()['users']
    assert [row['wechat_nickname'] for row in users] == ['黑毛猪粉丝']
    by_recipient = client.get('/api/admin/users?search=王小猪', headers=headers).get_json()['users']
    assert [row['id'] for row in by_recipient] == [recipient.id]

    orders = client.get('/api/admin/orders?search=黑毛猪粉丝', headers=headers).get_json()['orders']
    assert [row['order_number'] for row in orders] == ['GSF-HEI-1']

    deals = client.get('/api/admin/group-deals?search=冬至&include_products=0', headers=headers).get_json()['group_deals']
    assert [row['title'] for row in deals] == ['冬至吃点好的']
    assert deal.id == deals[0]['id']

    with app.app_context():
        spec = describe_endpoint('/api/admin/products', 'GET')
        query_names = {field['name'] for field in spec['query']}
        assert 'search' in query_names
        user_spec = describe_endpoint('/api/admin/users', 'GET')
        note = ' '.join(field['note'] for field in user_spec['query'])
        assert '微信昵称' in note and '收货人' in note

    with app.test_request_context(headers=headers):
        refused = call_admin_endpoint({'method': 'GET', 'path': '/api/admin/products'}, {})
    assert refused['error'] == '先缩小范围'
    assert any(field['name'] == 'search' for field in refused['filters'])


def test_describe_group_deal_update_lists_product_fields(app, db_session):
    from services.admin_agent_spec import describe_endpoint

    with app.app_context():
        spec = describe_endpoint('/api/admin/group-deals/37', 'PUT')
        order_spec = describe_endpoint('/api/admin/orders', 'POST')
    names = {field['name']: field for field in spec['body']}
    assert 'products' in names
    assert 'title' in names
    assert names['status']['note']
    item = names['products']['item']
    assert item['fields']
    product_fields = {field['name'] for field in item['fields']}
    assert 'product_id' in product_fields
    assert 'deal_stock_limit' in product_fields
    pickup = next(field for field in order_spec['body'] if field['name'] == 'pickup_location')
    assert '万锦' in pickup['note']
    assert 'markham' in pickup['note']


def test_product_catalog_keeps_every_matching_name():
    import json
    from services.admin_agent_tools import _present_admin_payload, _trim_payload

    products = []
    for index in range(40):
        products.append({
            'id': index + 1,
            'name': f'黑毛猪部位{index}',
            'pricing_type': 'per_item',
            'variants': [{'id': index + 100, 'name': f'猪肉韭菜{index}', 'is_active': True, 'description': 'x' * 500}],
            'images': ['https://example.com/' + ('a' * 300)],
            'description': '很长的描述' * 40,
            'price': 10 + index,
            'is_active': True,
            'category': {'id': 1, 'name': '猪肉', 'image': 'https://example.com/c.jpg'},
        })
    payload = _trim_payload(_present_admin_payload({'products': products}))
    names = [item.get('name') for item in payload['products'] if isinstance(item, dict)]
    assert names == [f'黑毛猪部位{index}' for index in range(40)]
    assert 'images' not in payload['products'][0]
    assert payload['products'][0]['options'] == [{'id': 100, 'name': '猪肉韭菜0'}]
    assert len(json.dumps(payload, ensure_ascii=False)) < 24000


def test_missing_key_returns_503(app, db_session):
    admin = _admin('+15550002008', email='info@digitelf.com')
    headers = _headers(admin)
    app.config['DEEPSEEK_API_KEY'] = ''
    client = app.test_client()
    thread_id = client.post('/api/admin/agent/threads', headers=headers).get_json()['id']
    response = client.post(
        f'/api/admin/agent/threads/{thread_id}/messages',
        headers=headers,
        json={'content': '在吗'},
    )
    assert response.status_code == 503
