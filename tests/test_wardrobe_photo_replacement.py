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

def test_owner_can_replace_wardrobe_photo(client, tmp_path):
    upload_dir = tmp_path / 'uploads'
    upload_dir.mkdir(exist_ok=True)
    client.application.config['UPLOAD_FOLDER'] = str(upload_dir)
    assert register(client, 'photo-replace@example.com').status_code == 302
    png = b'\x89PNG\r\n\x1a\n' + b'\x00' * 16
    client.post('/wardrobe/new', data={
        '_csrf_token': csrf(client), 'name': 'Photo shirt', 'item_type': 'Top',
        'image': (BytesIO(png), 'first.png')
    }, content_type='multipart/form-data')
    from app.db import get_db
    with client.application.app_context():
        item = get_db().execute('SELECT id,image_filename FROM clothing_items').fetchone()
    old_path = upload_dir / item['image_filename']
    response = client.post(f'/wardrobe/{item["id"]}/replace-image', data={
        '_csrf_token': csrf(client), 'image': (BytesIO(png), 'replacement.png')
    }, content_type='multipart/form-data')
    assert response.status_code == 302
    with client.application.app_context():
        saved = get_db().execute('SELECT image_filename FROM clothing_items WHERE id=?', (item['id'],)).fetchone()
    assert saved['image_filename'] != item['image_filename']
    assert not old_path.exists() and (upload_dir / saved['image_filename']).exists()
