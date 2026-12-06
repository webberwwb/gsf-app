"""Read request fields from the Marshmallow schema a route already uses."""
import ast
from functools import lru_cache

from flask import current_app


def describe_endpoint(path, method):
    rule, view = _match(path, method)
    if rule is None:
        return {'summary': '没有这个接口', 'error': '没有这个接口'}
    doc = ((view.__doc__ or '').strip().split('\n')[0][:160] if view else '')
    schema = _schema_for(view)
    body = _schema_fields(schema) if schema is not None else []
    template = str(rule.rule)
    summary = f'{method} {template}'
    result = {
        'summary': summary,
        'method': method,
        'path': template,
        'doc': doc,
        'body': body,
    }
    if method in ('POST', 'PUT', 'PATCH') and not body:
        result['note'] = '这条没有单独的字段说明。先调用，按返回的错误改。'
    query_fields = LIST_QUERY.get(template) if method == 'GET' else None
    if query_fields:
        result['query'] = query_fields
        result['note'] = '先用 search 或筛选缩小，再从结果里挑。不要不带条件拉全表。'
    return result


# Query filters on list routes. describe_admin_endpoint returns these to the agent.
LIST_QUERY = {
    '/api/admin/products': [
        {'name': 'search', 'note': '商品名或分类名。忽略空格和大小写。查商品时先带这个。'},
        {'name': 'category_id', 'note': '只看这个分类'},
        {'name': 'is_active', 'note': '1 在售，0 下架'},
        {'name': 'sort', 'note': 'custom、name、created_at、popularity'},
    ],
    '/api/admin/product-categories': [
        {'name': 'search', 'note': '分类名。忽略空格和大小写。'},
        {'name': 'sort', 'note': 'custom 或 name'},
    ],
    '/api/admin/users': [
        {'name': 'search', 'note': '电话、昵称、邮箱、微信号、微信昵称、收货人姓名。忽略空格和大小写。'},
        {'name': 'status', 'note': '用户状态'},
        {'name': 'role', 'note': '角色，例如 admin、fulfillment'},
        {'name': 'page', 'note': '页码，从 1 开始'},
        {'name': 'per_page', 'note': '每页条数'},
    ],
    '/api/admin/orders': [
        {'name': 'search', 'note': '订单号、电话、昵称、微信号、微信昵称、收货人。忽略空格和大小写。'},
        {'name': 'group_deal_id', 'note': '只看这一期团购的订单'},
        {'name': 'status', 'note': '订单状态'},
        {'name': 'payment_status', 'note': '付款状态'},
        {'name': 'payment_method', 'note': '付款方式'},
        {'name': 'delivery_method', 'note': '配送方式'},
        {'name': 'user_source', 'note': '用户来源'},
        {'name': 'page', 'note': '页码'},
        {'name': 'per_page', 'note': '每页条数'},
    ],
    '/api/admin/group-deals': [
        {'name': 'search', 'note': '团购标题或说明。忽略空格和大小写。查某一期先带这个。最新一期用专门的最近团购工具。'},
        {'name': 'status', 'note': '团购状态，例如 draft、active、preparing'},
        {'name': 'include_products', 'note': '0 不带商品，只要标题和日期'},
        {'name': 'page', 'note': '页码'},
        {'name': 'per_page', 'note': '每页条数'},
    ],
    '/api/admin/suppliers': [
        {'name': 'search', 'note': '供应商名、联系人、电话、邮箱。'},
        {'name': 'status', 'note': 'active 或 inactive'},
        {'name': 'page', 'note': '页码'},
        {'name': 'per_page', 'note': '每页条数'},
    ],
}

# A list call must include one of these. page、sort 不算缩小范围。
LIST_NARROW = {
    '/api/admin/products': ('search', 'category_id'),
    '/api/admin/users': ('search',),
    '/api/admin/orders': ('search', 'group_deal_id'),
    '/api/admin/group-deals': ('search', 'status'),
    '/api/admin/suppliers': ('search', 'status'),
}


def _match(path, method):
    method = (method or 'GET').upper()
    text = (path or '').strip().split('?', 1)[0]
    if not text.startswith('/api/'):
        text = '/api/admin' + (text if text.startswith('/') else '/' + text)
    if not text.startswith('/api/admin/') or text.startswith('/api/admin/agent'):
        return None, None
    rules = [
        rule for rule in current_app.url_map.iter_rules()
        if method in rule.methods and not str(rule.rule).startswith('/api/admin/agent')
    ]
    if '<' in text:
        for rule in rules:
            if str(rule.rule) == text:
                return rule, current_app.view_functions.get(rule.endpoint)
        return None, None
    try:
        endpoint, _args = current_app.url_map.bind('').match(text, method=method)
    except Exception:
        return None, None
    rule = next((item for item in rules if item.endpoint == endpoint), None)
    return rule, current_app.view_functions.get(endpoint)


@lru_cache(maxsize=64)
def _calls_in_file(filename):
    try:
        source = open(filename, encoding='utf-8').read()
    except OSError:
        return {}
    tree = ast.parse(source)
    found = {}
    for node in tree.body:
        if not isinstance(node, ast.FunctionDef):
            continue
        for child in ast.walk(node):
            if not isinstance(child, ast.Call):
                continue
            func = child.func
            if not isinstance(func, ast.Name) or func.id != 'validate_request':
                continue
            if child.args and isinstance(child.args[0], ast.Name):
                found[node.name] = child.args[0].id
                break
    return found


def _schema_for(view):
    if view is None:
        return None
    code = getattr(view, '__code__', None)
    if code is None:
        return None
    name = _calls_in_file(code.co_filename).get(view.__name__)
    if not name:
        return None
    return getattr(view, '__globals__', {}).get(name)


def _schema_fields(schema_cls, depth=0):
    if schema_cls is None or depth > 2:
        return []
    try:
        fields = schema_cls().fields
    except Exception:
        return []
    described = []
    for name, field in list(fields.items())[:30]:
        described.append(_describe_field(name, field, depth))
    return described


def _validators(field):
    found = []
    raw = getattr(field, 'validators', None) or []
    if isinstance(raw, (list, tuple)):
        found.extend(raw)
    extra = getattr(field, 'validate', None)
    if isinstance(extra, (list, tuple)):
        found.extend(item for item in extra if item not in found)
    elif extra is not None and extra not in found:
        found.append(extra)
    return found


def _describe_field(name, field, depth):
    kind = field.__class__.__name__
    if kind.endswith('Field'):
        kind = kind[:-5]
    notes = []
    if getattr(field, 'allow_none', False):
        notes.append('可为 null')
    meta_note = (getattr(field, 'metadata', None) or {}).get('note')
    if meta_note:
        notes.append(str(meta_note))
    for validator in _validators(field):
        label = validator.__class__.__name__
        if label == 'OneOf':
            choices = [str(choice) for choice in list(validator.choices)[:12]]
            notes.append('可选 ' + '、'.join(choices))
        elif label == 'Range' and getattr(validator, 'min', None) is not None:
            notes.append(f'最小 {validator.min}')
        elif label == 'Length':
            if getattr(validator, 'min', None):
                notes.append(f'最短 {validator.min}')
            if getattr(validator, 'max', None):
                notes.append(f'最长 {validator.max}')
    spec = {
        'name': name,
        'type': kind,
        'required': bool(getattr(field, 'required', False)),
    }
    if notes:
        spec['note'] = '；'.join(notes)
    if kind == 'Nested' and depth < 2:
        nested = field.nested if isinstance(field.nested, type) else None
        spec['fields'] = _schema_fields(nested, depth + 1)
    elif kind == 'List' and depth < 2 and getattr(field, 'inner', None) is not None:
        spec['item'] = _describe_field('item', field.inner, depth + 1)
        spec['item'].pop('name', None)
    return spec
