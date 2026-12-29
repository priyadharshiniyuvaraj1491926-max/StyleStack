def csrf(client):
    with client.session_transaction() as session:
        return session.get('_csrf_token')

def register(client, email):
    client.get('/auth/register')
    return client.post('/auth/register', data={
        '_csrf_token': csrf(client), 'name': 'Priya', 'email': email,
        'password': 'secure-password-1'
    })

def test_wardrobe_filters_by_season_colour_and_category(client):
    assert register(client, 'wardrobe-filters@example.com').status_code == 302
    for name, colour, category, season in [
        ('Blue summer shirt', 'Blue', 'Casual', 'Summer'),
        ('Black winter coat', 'Black', 'Formal', 'Winter')
    ]:
        client.post('/wardrobe/new', data={
            '_csrf_token': csrf(client), 'name': name, 'item_type': 'Top',
            'colour': colour, 'category': category, 'season': season
        })
    response = client.get('/wardrobe/?colour=Blue&category=Casual&season=Summer')
    assert response.status_code == 200
    assert b'Blue summer shirt' in response.data
    assert b'Black winter coat' not in response.data

def test_wardrobe_sort_parameter_is_whitelisted(client):
    assert register(client, 'wardrobe-sort@example.com').status_code == 302
    for name in ('Zulu jacket', 'Alpha shirt'):
        client.post('/wardrobe/new', data={
            '_csrf_token': csrf(client), 'name': name, 'item_type': 'Top'
        })
    response = client.get('/wardrobe/?sort=name')
    assert response.status_code == 200
    assert response.data.index(b'Alpha shirt') < response.data.index(b'Zulu jacket')
    assert client.get('/wardrobe/?sort=unexpected').status_code == 200
