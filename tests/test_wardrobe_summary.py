def csrf(client):
    with client.session_transaction() as session:
        return session.get('_csrf_token')

def register(client, email):
    client.get('/auth/register')
    return client.post('/auth/register', data={
        '_csrf_token': csrf(client), 'name': 'Priya', 'email': email,
        'password': 'secure-password-1'
    })

def test_wardrobe_summary_aggregates_only_current_users_items(client):
    assert register(client, 'summary@example.com').status_code == 302
    for name, category, season, colour in [
        ('Summer tee', 'Casual', 'Summer', 'Blue'),
        ('Office shirt', 'Formal', 'Winter', 'White')
    ]:
        client.post('/wardrobe/new', data={
            '_csrf_token': csrf(client), 'name': name, 'item_type': 'Top',
            'category': category, 'season': season, 'colour': colour
        })
    response = client.get('/wardrobe/summary')
    assert response.status_code == 200
    assert b'Summer tee' not in response.data
    assert b'2' in response.data and b'Casual' in response.data and b'Formal' in response.data

def test_wardrobe_summary_is_login_protected(client):
    assert client.get('/wardrobe/summary').status_code in (302, 401)
