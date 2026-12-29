def csrf(client):
    with client.session_transaction() as session:
        return session.get('_csrf_token')

def register(client, email):
    client.get('/auth/register')
    return client.post('/auth/register', data={
        '_csrf_token': csrf(client), 'name': 'Priya', 'email': email,
        'password': 'secure-password-1'
    })

def test_owner_can_edit_outfit_and_items(client):
    assert register(client, 'outfit-edit@example.com').status_code == 302
    client.post('/wardrobe/new', data={'_csrf_token': csrf(client), 'name': 'Blue shirt', 'item_type': 'Top'})
    from app.db import get_db
    with client.application.app_context():
        item = get_db().execute('SELECT id FROM clothing_items').fetchone()
    client.post('/outfits/new', data={'_csrf_token': csrf(client), 'name': 'Work look', 'item_ids': [str(item[0])]})
    with client.application.app_context():
        outfit = get_db().execute('SELECT id FROM outfits').fetchone()
    page = client.get(f'/outfits/{outfit[0]}/edit')
    assert page.status_code == 200 and b'Work look' in page.data
    response = client.post(f'/outfits/{outfit[0]}/edit', data={
        '_csrf_token': csrf(client), 'name': 'Updated work look',
        'notes': 'Smart casual', 'item_ids': [str(item[0])]
    })
    assert response.status_code == 302
    with client.application.app_context():
        saved = get_db().execute('SELECT name, notes FROM outfits WHERE id=?', (outfit[0],)).fetchone()
    assert tuple(saved) == ('Updated work look', 'Smart casual')

def test_outfit_edit_rejects_foreign_outfit_and_item(client):
    assert register(client, 'outfit-private@example.com').status_code == 302
    client.post('/wardrobe/new', data={'_csrf_token': csrf(client), 'name': 'Own shirt', 'item_type': 'Top'})
    from app.db import get_db
    with client.application.app_context():
        item = get_db().execute('SELECT id FROM clothing_items').fetchone()
    client.post('/outfits/new', data={'_csrf_token': csrf(client), 'name': 'Private look', 'item_ids': [str(item[0])]})
    with client.application.app_context():
        outfit = get_db().execute('SELECT id FROM outfits').fetchone()
    client.post('/auth/logout', data={'_csrf_token': csrf(client)})
    assert register(client, 'outfit-other@example.com').status_code == 302
    assert client.get(f'/outfits/{outfit[0]}/edit').status_code == 404
