def csrf(client):
    with client.session_transaction() as session:
        return session.get('_csrf_token')

def register(client, email):
    client.get('/auth/register')
    return client.post('/auth/register', data={'_csrf_token': csrf(client), 'name': 'Priya', 'email': email, 'password': 'secure-password-1'})

def test_outfit_sort_orders_by_name(client):
    assert register(client, 'outfit-sort@example.com').status_code == 302
    client.post('/wardrobe/new', data={'_csrf_token': csrf(client), 'name': 'Test shirt', 'item_type': 'Top'})
    client.post('/outfits/new', data={'_csrf_token': csrf(client), 'name': 'Zulu look', 'item_ids': ['1']})
    client.post('/outfits/new', data={'_csrf_token': csrf(client), 'name': 'Alpha look', 'item_ids': ['1']})
    response = client.get('/outfits/?sort=name')
    assert response.status_code == 200
    assert response.data.index(b'Alpha look') < response.data.index(b'Zulu look')
    assert client.get('/outfits/?sort=invalid').status_code == 200
