def csrf(client):
    with client.session_transaction() as session:
        return session.get('_csrf_token')

def register(client, email):
    client.get('/auth/register')
    return client.post('/auth/register', data={
        '_csrf_token': csrf(client), 'name': 'Priya', 'email': email,
        'password': 'secure-password-1'
    })

def test_wardrobe_detail_shows_item_metadata(client):
    assert register(client, 'wardrobe-detail@example.com').status_code == 302
    client.post('/wardrobe/new', data={
        '_csrf_token': csrf(client), 'name': 'Linen shirt', 'item_type': 'Top',
        'category': 'Casual', 'colour': 'White', 'season': 'Summer',
        'notes': 'Breathable cotton'
    })
    from app.db import get_db
    with client.application.app_context():
        item = get_db().execute('SELECT id FROM clothing_items').fetchone()
    response = client.get(f'/wardrobe/{item[0]}')
    assert response.status_code == 200
    assert b'Linen shirt' in response.data
    assert b'Breathable cotton' in response.data

def test_wardrobe_detail_hides_other_users_items(client):
    assert register(client, 'detail-owner@example.com').status_code == 302
    client.post('/wardrobe/new', data={
        '_csrf_token': csrf(client), 'name': 'Private jacket', 'item_type': 'Outerwear'
    })
    from app.db import get_db
    with client.application.app_context():
        item = get_db().execute('SELECT id FROM clothing_items').fetchone()
    client.post('/auth/logout', data={'_csrf_token': csrf(client)})
    assert register(client, 'detail-visitor@example.com').status_code == 302
    assert client.get(f'/wardrobe/{item[0]}').status_code == 404
