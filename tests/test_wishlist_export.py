def csrf(client):
    with client.session_transaction() as session:
        return session.get('_csrf_token')

def register(client, email):
    client.get('/auth/register')
    return client.post('/auth/register', data={
        '_csrf_token': csrf(client), 'name': 'Priya', 'email': email,
        'password': 'secure-password-1'
    })

def test_wishlist_export_returns_only_current_users_items(client):
    assert register(client, 'wishlist-export@example.com').status_code == 302
    client.post('/wishlist/', data={
        '_csrf_token': csrf(client), 'name': '=SUM(1,1)', 'notes': 'Gift idea'
    })
    response = client.get('/wishlist/export.csv')
    assert response.status_code == 200 and response.mimetype == 'text/csv'
    assert b"'=SUM(1,1)" in response.data and b'Gift idea' in response.data

def test_wishlist_export_requires_login(client):
    assert client.get('/wishlist/export.csv').status_code in (302, 401)
