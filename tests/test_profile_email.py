def csrf(client):
    with client.session_transaction() as session:
        return session.get('_csrf_token')

def register(client, email):
    client.get('/auth/register')
    return client.post('/auth/register', data={
        '_csrf_token': csrf(client), 'name': 'Priya', 'email': email,
        'password': 'secure-password-1'
    })

def test_profile_rejects_malformed_email_addresses(client):
    assert register(client, 'profile-email@example.com').status_code == 302
    for email in ('missing-at.example.com', 'user@localhost', 'user..name@example.com', '.user@example.com'):
        response = client.post('/profile/', data={
            '_csrf_token': csrf(client), 'name': 'Priya', 'email': email
        })
        assert response.status_code == 400

def test_profile_normalizes_valid_email_address(client):
    assert register(client, 'profile-normalize@example.com').status_code == 302
    response = client.post('/profile/', data={
        '_csrf_token': csrf(client), 'name': 'Priya Y',
        'email': 'Priya.New@Example.com'
    })
    assert response.status_code == 302
    from app.db import get_db
    with client.application.app_context():
        saved = get_db().execute('SELECT email FROM users').fetchone()
    assert saved['email'] == 'priya.new@example.com'
