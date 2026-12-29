def csrf(client):
    with client.session_transaction() as session:
        return session.get('_csrf_token')

def register(client, email):
    client.get('/auth/register')
    return client.post('/auth/register', data={'_csrf_token': csrf(client), 'name': 'Priya', 'email': email, 'password': 'secure-password-1'})

def test_profile_displays_private_collection_counts(client):
    assert register(client, 'profile-overview@example.com').status_code == 302
    client.post('/wardrobe/new', data={'_csrf_token': csrf(client), 'name': 'Blue shirt', 'item_type': 'Top'})
    client.post('/wishlist/', data={'_csrf_token': csrf(client), 'name': 'Brown shoes'})
    response = client.get('/profile/')
    assert response.status_code == 200
    assert b'Wardrobe items' in response.data and b'Saved outfits' in response.data and b'Wishlist items' in response.data
