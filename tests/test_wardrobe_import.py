from io import BytesIO

def csrf(client):
    with client.session_transaction() as session:
        return session.get('_csrf_token')

def register(client, email):
    client.get('/auth/register')
    return client.post('/auth/register', data={
        '_csrf_token': csrf(client), 'name': 'Priya', 'email': email,
        'password': 'secure-password-1'
    })

def test_wardrobe_csv_import_creates_rows_for_current_user(client):
    assert register(client, 'csv-import@example.com').status_code == 302
    payload = b'name,item_type,category,colour,season,notes\nLinen shirt,Top,Casual,White,Summer,Light\nBlue jeans,Bottom,Casual,Blue,All season,Denim\n'
    response = client.post('/wardrobe/import.csv', data={
        '_csrf_token': csrf(client), 'file': (BytesIO(payload), 'wardrobe.csv')
    }, content_type='multipart/form-data')
    assert response.status_code == 302
    from app.db import get_db
    with client.application.app_context():
        rows = get_db().execute('SELECT name,colour FROM clothing_items ORDER BY name').fetchall()
    assert [(row['name'], row['colour']) for row in rows] == [('Blue jeans', 'Blue'), ('Linen shirt', 'White')]

def test_wardrobe_csv_import_rejects_missing_required_columns(client):
    assert register(client, 'csv-import-invalid@example.com').status_code == 302
    response = client.post('/wardrobe/import.csv', data={
        '_csrf_token': csrf(client), 'file': (BytesIO(b'title,colour\nHat,Black\n'), 'bad.csv')
    }, content_type='multipart/form-data')
    assert response.status_code == 302
    from app.db import get_db
    with client.application.app_context():
        assert get_db().execute('SELECT COUNT(*) FROM clothing_items').fetchone()[0] == 0
