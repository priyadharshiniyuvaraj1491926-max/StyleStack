def csrf(client):
    with client.session_transaction() as session:
        return session.get('_csrf_token')

def test_registration_rejects_short_password(client):
    client.get('/auth/register')
    response = client.post('/auth/register', data={
        '_csrf_token': csrf(client), 'name': 'Priya',
        'email': 'short-password@example.com', 'password': 'short123'
    })
    assert response.status_code == 400
    from app.db import get_db
    with client.application.app_context():
        assert get_db().execute('SELECT COUNT(*) FROM users').fetchone()[0] == 0

def test_registration_accepts_password_with_ten_characters(client):
    client.get('/auth/register')
    response = client.post('/auth/register', data={
        '_csrf_token': csrf(client), 'name': 'Priya',
        'email': 'long-password@example.com', 'password': 'secure-pass-123'
    })
    assert response.status_code == 302
