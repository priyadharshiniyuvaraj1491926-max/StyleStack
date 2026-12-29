def csrf(client):
    with client.session_transaction() as session:
        return session.get('_csrf_token')

def register(client, email):
    client.get('/auth/register')
    return client.post('/auth/register', data={'_csrf_token': csrf(client), 'name': 'Priya', 'email': email, 'password': 'secure-password-1'})

def test_wishlist_bulk_delete_removes_selected_entries(client):
    assert register(client, 'wishlist-bulk@example.com').status_code == 302
    for name in ('Boots', 'Handbag'):
        client.post('/wishlist/', data={'_csrf_token': csrf(client), 'name': name})
    from app.db import get_db
    with client.application.app_context():
        ids = [str(row['id']) for row in get_db().execute('SELECT id FROM wishlist ORDER BY id')]
    response = client.post('/wishlist/bulk-delete', data={'_csrf_token': csrf(client), 'item_ids': ids})
    assert response.status_code == 302
    with client.application.app_context():
        assert get_db().execute('SELECT COUNT(*) FROM wishlist').fetchone()[0] == 0

def test_wishlist_bulk_delete_rejects_foreign_item(client):
    assert register(client, 'wishlist-bulk-owner@example.com').status_code == 302
    client.post('/wishlist/', data={'_csrf_token': csrf(client), 'name': 'Private item'})
    from app.db import get_db
    with client.application.app_context():
        item = get_db().execute('SELECT id FROM wishlist').fetchone()
    client.post('/auth/logout', data={'_csrf_token': csrf(client)})
    assert register(client, 'wishlist-bulk-other@example.com').status_code == 302
    assert client.post('/wishlist/bulk-delete', data={'_csrf_token': csrf(client), 'item_ids': [str(item['id'])]}).status_code == 404
