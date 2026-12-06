"""Variation descriptions survive catalog edits and reach customer payloads."""
from datetime import timedelta

import pytest

from models import db
from models.base import utc_now
from models.product_variant import ProductVariant
from models.user import AuthToken, User, UserRole


@pytest.fixture
def admin_client(app):
    admin = User(phone='+15550003901', nickname='Catalog admin', status='active')
    db.session.add(admin)
    db.session.flush()
    db.session.add(UserRole(user_id=admin.id, role='admin'))
    token = AuthToken(
        user_id=admin.id,
        token='variant-description-admin',
        token_type='bearer',
        expires_at=utc_now() + timedelta(days=1),
    )
    db.session.add(token)
    db.session.commit()
    return app.test_client(), {'Authorization': f'Bearer {token.token}'}


def test_variant_description_catalog_round_trip(admin_client):
    client, headers = admin_client
    response = client.post('/api/admin/products', headers=headers, json={
        'name': 'Chicken',
        'pricing_type': 'per_item',
        'pricing_data': {'price': 10},
        'variants': [
            {'name': '开膛', 'description': '  无蛋&内脏\n详细说明  '},
            {'name': '不开膛'},
        ],
    })
    assert response.status_code == 201, response.get_json()
    product = response.get_json()['product']
    product_id = product['id']
    variant, no_description = product['variants']
    assert variant['name'] == '开膛'
    assert variant['description'] == '无蛋&内脏\n详细说明'
    assert no_description['description'] is None
    assert db.session.get(ProductVariant, variant['id']).description == variant['description']

    public = client.get(f'/api/products/{product_id}').get_json()['product']
    assert public['variants'][0]['description'] == variant['description']

    def update(description_fields):
        response = client.put(f'/api/admin/products/{product_id}', headers=headers, json={
            'variants': [
                {'id': variant['id'], 'name': '开膛', **description_fields},
                {'id': no_description['id'], 'name': '不开膛'},
            ],
        })
        assert response.status_code == 200, response.get_json()
        return response.get_json()['product']['variants'][0]

    # Older clients omitting this optional field must preserve existing text.
    assert update({})['description'] == variant['description']
    assert update({'description': '带蛋&内脏'})['description'] == '带蛋&内脏'
    assert update({'description': ' \n '})['description'] is None
    assert update({'description': None})['description'] is None


def test_variant_description_migration_preserves_existing_names():
    import importlib.util
    from pathlib import Path

    import sqlalchemy as sa
    from alembic.migration import MigrationContext
    from alembic.operations import Operations

    path = Path(__file__).resolve().parents[1] / 'migrations/versions/add_variant_description.py'
    spec = importlib.util.spec_from_file_location('variant_description_migration', path)
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)

    engine = sa.create_engine('sqlite:///:memory:')
    with engine.begin() as connection:
        connection.execute(sa.text('CREATE TABLE product_variants (id INTEGER PRIMARY KEY, name VARCHAR(255) NOT NULL)'))
        connection.execute(sa.text('INSERT INTO product_variants (id, name) VALUES (1, :name)'), {'name': '开膛（无蛋&内脏）'})
        with Operations.context(MigrationContext.configure(connection)):
            migration.upgrade()
            row = connection.execute(sa.text('SELECT name, description FROM product_variants')).one()
            assert row == ('开膛（无蛋&内脏）', None)
            migration.downgrade()
        assert [column['name'] for column in sa.inspect(connection).get_columns('product_variants')] == ['id', 'name']
    engine.dispose()
