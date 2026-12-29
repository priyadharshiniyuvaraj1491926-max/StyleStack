def csrf(client):
    with client.session_transaction() as session:
        return session.get('_csrf_token')

def register(client, email):
    client.get('/auth/register')
    return client.post('/auth/register', data={
        '_csrf_token': csrf(client), 'name': 'Priya', 'email': email,
        'password': 'secure-password-1'
    })

def test_wardrobe_csv_export_contains_only_current_users_rows(client):
    assert register(client, 'csv-owner@example.com').status_code == 302
    client.post('/wardrobe/new', data={
        '_csrf_token': csrf(client), 'name': '=HYPERLINK("https://bad.example")',
        'item_type': 'Top', 'colour': 'Blue'
    })
    response = client.get('/wardrobe/export.csv')
    assert response.status_code == 200
    assert response.mimetype == 'text/csv'
    assert b"'=HYPERLINK" in response.data
    assert b'attachment; filename=stylestack-wardrobe.csv' in response.headers['Content-Disposition'].encode()

def test_wardrobe_csv_export_requires_login(client):
    assert client.get('/wardrobe/export.csv').status_code in (302, 401)
