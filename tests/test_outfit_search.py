def csrf(client):
    with client.session_transaction() as session:
        return session.get('_csrf_token')

def register(client, email):
    client.get('/auth/register')
    return client.post('/auth/register', data={
        '_csrf_token': csrf(client), 'name': 'Priya', 'email': email,
        'password': 'secure-password-1'
    })

def test_outfit_search_matches_name_and_notes(client):
    assert register(client, 'outfit-search@example.com').status_code == 302
    client.post('/wardrobe/new', data={'_csrf_token': csrf(client), 'name': 'Test shirt', 'item_type': 'Top'})
    client.post('/outfits/new', data={
        '_csrf_token': csrf(client), 'name': 'Beach day',
        'notes': 'Light and breezy', 'item_ids': ['1']
    })
    client.post('/outfits/new', data={
        '_csrf_token': csrf(client), 'name': 'Office wear',
        'notes': 'Formal navy look', 'item_ids': ['1']
    })
    by_name = client.get('/outfits/?q=Beach')
    assert b'Beach day' in by_name.data and b'Office wear' not in by_name.data
    by_notes = client.get('/outfits/?q=navy')
    assert b'Office wear' in by_notes.data and b'Beach day' not in by_notes.data
