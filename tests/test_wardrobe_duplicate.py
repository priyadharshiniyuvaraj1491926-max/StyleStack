def csrf(client):
    with client.session_transaction() as session:
        return session.get('_csrf_token')

def register(client, email):
    client.get('/auth/register')
    return client.post('/auth/register', data={
        '_csrf_token': csrf(client), 'name': 'Priya', 'email': email,
        'password': 'secure-password-1'
    })

def test_owner_can_duplicate_wardrobe_item(client):
    assert register(client, 'duplicate-item@example.com').status_code == 302
    client.post('/wardrobe/new', data={
        '_csrf_token': csrf(client), 'name': 'Linen shirt', 'item_type': 'Top',
        'category': 'Casual', 'colour': 'White', 'season': 'Summer',
        'notes': 'Cotton'
    })
    from app.db import get_db
    with client.application.app_context():
        item = get_db().execute('SELECT id FROM clothing_items').fetchone()
    response = client.post(f'/wardrobe/{item["id"]}/duplicate', data={'_csrf_token': csrf(client)})
    assert response.status_code == 302
    with client.application.app_context():
        rows = get_db().execute('SELECT name,category,colour,notes FROM clothing_items ORDER BY id').fetchall()
    assert [row['name'] for row in rows] == ['Linen shirt', 'Linen shirt (copy)']
    assert tuple(rows[1][key] for key in ('category','colour','notes')) == ('Casual','White','Cotton')

def test_user_cannot_duplicate_another_users_wardrobe_item(client):
    assert register(client, 'duplicate-item-owner@example.com').status_code == 302
    client.post('/wardrobe/new', data={'_csrf_token': csrf(client), 'name': 'Private shirt', 'item_type': 'Top'})
    from app.db import get_db
    with client.application.app_context():
        item = get_db().execute('SELECT id FROM clothing_items').fetchone()
    client.post('/auth/logout', data={'_csrf_token': csrf(client)})
    assert register(client, 'duplicate-item-other@example.com').status_code == 302
    assert client.post(f'/wardrobe/{item["id"]}/duplicate', data={'_csrf_token': csrf(client)}).status_code == 404
