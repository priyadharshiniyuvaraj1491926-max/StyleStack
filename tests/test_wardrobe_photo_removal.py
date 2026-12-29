from io import BytesIO
import os

def csrf(client):
    with client.session_transaction() as session:
        return session.get('_csrf_token')

def register(client, email):
    client.get('/auth/register')
    return client.post('/auth/register', data={
        '_csrf_token': csrf(client), 'name': 'Priya', 'email': email,
        'password': 'secure-password-1'
    })

def test_owner_can_remove_wardrobe_photo(client, tmp_path):
    upload_dir = tmp_path / 'uploads'
    upload_dir.mkdir(exist_ok=True)
    client.application.config['UPLOAD_FOLDER'] = str(upload_dir)
    assert register(client, 'photo-remove@example.com').status_code == 302
    png = b'\x89PNG\r\n\x1a\n' + b'\x00' * 16
    client.post('/wardrobe/new', data={
        '_csrf_token': csrf(client), 'name': 'Photo top', 'item_type': 'Top',
        'image': (BytesIO(png), 'top.png')
    }, content_type='multipart/form-data')
    from app.db import get_db
    with client.application.app_context():
        row = get_db().execute('SELECT id,image_filename FROM clothing_items').fetchone()
    file_path = upload_dir / row['image_filename']
    assert file_path.exists()
    response = client.post(f'/wardrobe/{row["id"]}/remove-image', data={'_csrf_token': csrf(client)})
    assert response.status_code == 302 and not file_path.exists()
    with client.application.app_context():
        saved = get_db().execute('SELECT image_filename FROM clothing_items WHERE id=?', (row['id'],)).fetchone()
    assert saved['image_filename'] is None
