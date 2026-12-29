def csrf(client):
    with client.session_transaction() as session:
        return session.get('_csrf_token')

def register(client, email):
    client.get('/auth/register')
    return client.post('/auth/register', data={
        '_csrf_token': csrf(client), 'name': 'Priya', 'email': email,
        'password': 'secure-password-1'
    })

def test_outfit_detail_lists_saved_clothing(client):
    assert register(client, 'outfit-detail@example.com').status_code == 302
    client.post('/wardrobe/new', data={'_csrf_token': csrf(client), 'name': 'White shirt', 'item_type': 'Top', 'colour': 'White'})
    from app.db import get_db
    with client.application.app_context():
        item = get_db().execute('SELECT id FROM clothing_items').fetchone()
    client.post('/outfits/new', data={'_csrf_token': csrf(client), 'name': 'Summer look', 'item_ids': [str(item[0])]})
    with client.application.app_context():
        outfit = get_db().execute('SELECT id FROM outfits').fetchone()
    response = client.get(f'/outfits/{outfit[0]}')
    assert response.status_code == 200
    assert b'Summer look' in response.data and b'White shirt' in response.data

def test_outfit_detail_is_owner_only(client):
    assert register(client, 'outfit-detail-owner@example.com').status_code == 302
    client.post('/wardrobe/new', data={'_csrf_token': csrf(client), 'name': 'Private top', 'item_type': 'Top'})
    client.post('/outfits/new', data={'_csrf_token': csrf(client), 'name': 'Secret look', 'item_ids': ['1']})
    from app.db import get_db
    with client.application.app_context():
        outfit = get_db().execute('SELECT id FROM outfits').fetchone()
    client.post('/auth/logout', data={'_csrf_token': csrf(client)})
    assert register(client, 'outfit-detail-other@example.com').status_code == 302
    assert client.get(f'/outfits/{outfit[0]}').status_code == 404
