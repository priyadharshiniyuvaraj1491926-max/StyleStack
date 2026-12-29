def csrf(client):
    with client.session_transaction() as session:
        return session.get('_csrf_token')

def register(client, email):
    client.get('/auth/register')
    return client.post('/auth/register', data={
        '_csrf_token': csrf(client), 'name': 'Priya', 'email': email,
        'password': 'secure-password-1'
    })

def test_outfit_csv_export_includes_owned_outfits_and_pieces(client):
    assert register(client, 'outfit-export@example.com').status_code == 302
    client.post('/wardrobe/new', data={'_csrf_token': csrf(client), 'name': 'White shirt', 'item_type': 'Top'})
    from app.db import get_db
    with client.application.app_context():
        item = get_db().execute('SELECT id FROM clothing_items').fetchone()
    client.post('/outfits/new', data={'_csrf_token': csrf(client), 'name': 'Summer look', 'item_ids': [str(item[0])]})
    response = client.get('/outfits/export.csv')
    assert response.status_code == 200 and response.mimetype == 'text/csv'
    assert b'Summer look' in response.data and b'White shirt' in response.data

def test_outfit_csv_export_requires_login(client):
    assert client.get('/outfits/export.csv').status_code in (302, 401)
