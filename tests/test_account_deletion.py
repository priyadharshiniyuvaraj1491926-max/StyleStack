def csrf(client):
    with client.session_transaction() as session:
        return session.get('_csrf_token')

def register(client, email):
    client.get('/auth/register')
    return client.post('/auth/register', data={'_csrf_token': csrf(client), 'name': 'Priya', 'email': email, 'password': 'secure-password-1'})

def test_account_deletion_requires_password_and_confirmation(client):
    assert register(client, 'delete-account@example.com').status_code == 302
    bad = client.post('/profile/delete-account', data={'_csrf_token': csrf(client), 'current_password': 'wrong', 'confirmation': 'DELETE'})
    assert bad.status_code == 302
    bad_word = client.post('/profile/delete-account', data={'_csrf_token': csrf(client), 'current_password': 'secure-password-1', 'confirmation': 'delete'})
    assert bad_word.status_code == 302
    success = client.post('/profile/delete-account', data={'_csrf_token': csrf(client), 'current_password': 'secure-password-1', 'confirmation': 'DELETE'})
    assert success.status_code == 302
    from app.db import get_db
    with client.application.app_context():
        assert get_db().execute('SELECT COUNT(*) FROM users').fetchone()[0] == 0

def test_account_deletion_requires_login(client):
    assert client.post('/profile/delete-account').status_code in (302, 401)
