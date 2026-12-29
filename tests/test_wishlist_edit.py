def token(client):
    with client.session_transaction() as session:
        return session.get('_csrf_token')

def register(client, email):
    client.get('/auth/register')
    return client.post('/auth/register', data={
        '_csrf_token': token(client), 'name': 'Priya', 'email': email,
        'password': 'secure-password-1'
    })

def test_wishlist_item_can_be_edited(client):
    assert register(client, 'wish-edit@example.com').status_code == 302
    client.post('/wishlist/', data={
        '_csrf_token': token(client), 'name': 'Black boots', 'notes': 'For winter'
    })
    from app.db import get_db
    with client.application.app_context():
        item = get_db().execute('SELECT id FROM wishlist').fetchone()
    response = client.post(f'/wishlist/{item[0]}/edit', data={
        '_csrf_token': token(client), 'name': 'Brown boots', 'notes': 'For autumn'
    })
    assert response.status_code == 302
    with client.application.app_context():
        saved = get_db().execute('SELECT name, notes FROM wishlist WHERE id=?', (item[0],)).fetchone()
    assert tuple(saved) == ('Brown boots', 'For autumn')

def test_wishlist_edit_is_private_to_owner(client):
    assert register(client, 'wish-owner@example.com').status_code == 302
    client.post('/wishlist/', data={'_csrf_token': token(client), 'name': 'Private item'})
    from app.db import get_db
    with client.application.app_context():
        item = get_db().execute('SELECT id FROM wishlist').fetchone()
    client.post('/auth/logout', data={'_csrf_token': token(client)})
    assert register(client, 'wish-other@example.com').status_code == 302
    assert client.get(f'/wishlist/{item[0]}/edit').status_code == 404
