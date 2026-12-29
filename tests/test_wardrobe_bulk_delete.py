def csrf(client):
    with client.session_transaction() as session:
        return session.get('_csrf_token')

def register(client, email):
    client.get('/auth/register')
    return client.post('/auth/register', data={
        '_csrf_token': csrf(client), 'name': 'Priya', 'email': email,
        'password': 'secure-password-1'
    })

def add_item(client, name):
    return client.post('/wardrobe/new', data={
        '_csrf_token': csrf(client), 'name': name, 'item_type': 'Top'
    })

def test_bulk_delete_removes_selected_owned_items(client):
    assert register(client, 'bulk-delete@example.com').status_code == 302
    add_item(client, 'Blue shirt')
    add_item(client, 'White shirt')
    from app.db import get_db
    with client.application.app_context():
        ids = [str(row['id']) for row in get_db().execute('SELECT id FROM clothing_items ORDER BY id')]
    response = client.post('/wardrobe/bulk-delete', data={
        '_csrf_token': csrf(client), 'item_ids': ids
    })
    assert response.status_code == 302
    with client.application.app_context():
        assert get_db().execute('SELECT COUNT(*) FROM clothing_items').fetchone()[0] == 0

def test_bulk_delete_rejects_foreign_item_ids(client):
    assert register(client, 'bulk-owner@example.com').status_code == 302
    add_item(client, 'Private top')
    from app.db import get_db
    with client.application.app_context():
        item = get_db().execute('SELECT id FROM clothing_items').fetchone()
    client.post('/auth/logout', data={'_csrf_token': csrf(client)})
    assert register(client, 'bulk-other@example.com').status_code == 302
    response = client.post('/wardrobe/bulk-delete', data={
        '_csrf_token': csrf(client), 'item_ids': [str(item['id'])]
    })
    assert response.status_code == 404
