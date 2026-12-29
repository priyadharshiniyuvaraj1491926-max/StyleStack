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

def test_upload_rejects_non_image_disguised_as_png(client):
    assert register(client, 'fake-image@example.com').status_code == 302
    response = client.post('/wardrobe/new', data={
        '_csrf_token': csrf(client), 'name': 'Fake image', 'item_type': 'Top',
        'image': (BytesIO(b'This is not a PNG image'), 'fake.png')
    }, content_type='multipart/form-data')
    assert response.status_code == 400
    from app.db import get_db
    with client.application.app_context():
        assert get_db().execute('SELECT COUNT(*) FROM clothing_items').fetchone()[0] == 0

def test_upload_accepts_png_signature(client):
    assert register(client, 'real-image@example.com').status_code == 302
    png_header = b'\x89PNG\r\n\x1a\n' + b'\x00' * 16
    response = client.post('/wardrobe/new', data={
        '_csrf_token': csrf(client), 'name': 'Valid PNG', 'item_type': 'Top',
        'image': (BytesIO(png_header), 'valid.png')
    }, content_type='multipart/form-data')
    assert response.status_code == 302
