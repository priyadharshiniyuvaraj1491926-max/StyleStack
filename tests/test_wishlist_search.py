def csrf(client):
    with client.session_transaction() as session:
        return session.get('_csrf_token')

def register(client, email):
    client.get('/auth/register')
    return client.post('/auth/register', data={
        '_csrf_token': csrf(client), 'name': 'Priya', 'email': email,
        'password': 'secure-password-1'
    })

def test_wishlist_search_matches_name_and_notes(client):
    assert register(client, 'wishlist-search@example.com').status_code == 302
    client.post('/wishlist/', data={'_csrf_token': csrf(client), 'name': 'Leather tote', 'notes': 'Brown everyday bag'})
    client.post('/wishlist/', data={'_csrf_token': csrf(client), 'name': 'Running shoes', 'notes': 'For morning walks'})
    by_name = client.get('/wishlist/?q=Leather')
    assert b'Leather tote' in by_name.data and b'Running shoes' not in by_name.data
    by_notes = client.get('/wishlist/?q=morning')
    assert b'Running shoes' in by_notes.data and b'Leather tote' not in by_notes.data
