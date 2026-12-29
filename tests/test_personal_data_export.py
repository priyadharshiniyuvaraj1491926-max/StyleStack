def csrf(client):
    with client.session_transaction() as session:
        return session.get('_csrf_token')

def register(client, email):
    client.get('/auth/register')
    return client.post('/auth/register', data={'_csrf_token': csrf(client), 'name': 'Priya', 'email': email, 'password': 'secure-password-1'})

def test_personal_data_export_contains_account_content(client):
    assert register(client, 'data-export@example.com').status_code == 302
    client.post('/wardrobe/new', data={'_csrf_token': csrf(client), 'name': 'Blue shirt', 'item_type': 'Top'})
    client.post('/wishlist/', data={'_csrf_token': csrf(client), 'name': 'Brown shoes'})
    response = client.get('/profile/export.json')
    assert response.status_code == 200
    payload = response.get_json()
    assert payload['profile']['email'] == 'data-export@example.com'
    assert payload['wardrobe'][0]['name'] == 'Blue shirt'
    assert payload['wishlist'][0]['name'] == 'Brown shoes'
    assert 'password_hash' not in payload['profile']

def test_personal_data_export_requires_login(client):
    assert client.get('/profile/export.json').status_code in (302, 401)
