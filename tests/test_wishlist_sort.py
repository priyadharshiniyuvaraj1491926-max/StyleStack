def csrf(client):
    with client.session_transaction() as session:
        return session.get('_csrf_token')

def register(client, email):
    client.get('/auth/register')
    return client.post('/auth/register', data={
        '_csrf_token': csrf(client), 'name': 'Priya', 'email': email,
        'password': 'secure-password-1'
    })

def test_wishlist_sort_orders_by_name(client):
    assert register(client, 'wishlist-sort@example.com').status_code == 302
    for name in ('Zulu boots', 'Alpha bag'):
        client.post('/wishlist/', data={'_csrf_token': csrf(client), 'name': name})
    response = client.get('/wishlist/?sort=name')
    assert response.status_code == 200
    assert response.data.index(b'Alpha bag') < response.data.index(b'Zulu boots')
    assert client.get('/wishlist/?sort=unexpected').status_code == 200
