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
        '_csrf_token': csrf(client), 'name': name, 'item_type': 'Top',
        'category': 'Casual', 'colour': 'Blue', 'season': 'Summer',
        'notes': 'Original note'
    })

def test_owner_can_edit_wardrobe_item(client):
    assert register(client, 'edit@example.com').status_code == 302
    assert add_item(client, 'Old shirt').status_code == 302
    from app.db import get_db
    with client.application.app_context():
        item = get_db().execute('SELECT id FROM clothing_items').fetchone()
    page = client.get(f'/wardrobe/{item[0]}/edit')
    assert page.status_code == 200 and b'Old shirt' in page.data
    response = client.post(f'/wardrobe/{item[0]}/edit', data={
        '_csrf_token': csrf(client), 'name': 'Updated shirt',
        'item_type': 'Top', 'category': 'Work', 'colour': 'Navy',
        'season': 'Winter', 'notes': 'Updated note'
    })
    assert response.status_code == 302
    with client.application.app_context():
        saved = get_db().execute(
            'SELECT name, category, colour, notes FROM clothing_items WHERE id=?',
            (item[0],)
        ).fetchone()
    assert tuple(saved) == ('Updated shirt', 'Work', 'Navy', 'Updated note')

def test_user_cannot_edit_another_users_item(client):
    assert register(client, 'first-edit@example.com').status_code == 302
    assert add_item(client, 'Private shirt').status_code == 302
    from app.db import get_db
    with client.application.app_context():
        item = get_db().execute('SELECT id FROM clothing_items').fetchone()
    client.post('/auth/logout', data={'_csrf_token': csrf(client)})
    assert register(client, 'second-edit@example.com').status_code == 302
    assert client.get(f'/wardrobe/{item[0]}/edit').status_code == 404
    response = client.post(f'/wardrobe/{item[0]}/edit', data={
        '_csrf_token': csrf(client), 'name': 'Hijacked',
        'item_type': 'Top'
    })
    assert response.status_code == 404
