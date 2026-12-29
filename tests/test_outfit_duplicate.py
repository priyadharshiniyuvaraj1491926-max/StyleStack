def csrf(client):
    with client.session_transaction() as session:
        return session.get('_csrf_token')

def register(client, email):
    client.get('/auth/register')
    return client.post('/auth/register', data={
        '_csrf_token': csrf(client), 'name': 'Priya', 'email': email,
        'password': 'secure-password-1'
    })

def test_owner_can_duplicate_outfit_with_all_items(client):
    assert register(client, 'duplicate-outfit@example.com').status_code == 302
    client.post('/wardrobe/new', data={'_csrf_token': csrf(client), 'name': 'Blue top', 'item_type': 'Top'})
    from app.db import get_db
    with client.application.app_context():
        item = get_db().execute('SELECT id FROM clothing_items').fetchone()
    client.post('/outfits/new', data={'_csrf_token': csrf(client), 'name': 'Weekend look', 'notes': 'Relaxed', 'item_ids': [str(item[0])]})
    with client.application.app_context():
        original = get_db().execute('SELECT id FROM outfits').fetchone()
    response = client.post(f'/outfits/{original[0]}/duplicate', data={'_csrf_token': csrf(client)})
    assert response.status_code == 302
    with client.application.app_context():
        rows = get_db().execute('SELECT name FROM outfits ORDER BY id').fetchall()
        links = get_db().execute('SELECT COUNT(*) FROM outfit_items').fetchone()[0]
    assert [row['name'] for row in rows] == ['Weekend look', 'Weekend look (copy)']
    assert links == 2

def test_user_cannot_duplicate_another_users_outfit(client):
    assert register(client, 'duplicate-owner@example.com').status_code == 302
    client.post('/wardrobe/new', data={'_csrf_token': csrf(client), 'name': 'Private top', 'item_type': 'Top'})
    client.post('/outfits/new', data={'_csrf_token': csrf(client), 'name': 'Private look', 'item_ids': ['1']})
    from app.db import get_db
    with client.application.app_context():
        outfit = get_db().execute('SELECT id FROM outfits').fetchone()
    client.post('/auth/logout', data={'_csrf_token': csrf(client)})
    assert register(client, 'duplicate-other@example.com').status_code == 302
    assert client.post(f'/outfits/{outfit[0]}/duplicate', data={'_csrf_token': csrf(client)}).status_code == 404
