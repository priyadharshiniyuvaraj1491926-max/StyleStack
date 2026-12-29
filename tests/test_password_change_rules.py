def csrf(client):
    with client.session_transaction() as session:
        return session.get('_csrf_token')

def register(client, email):
    client.get('/auth/register')
    return client.post('/auth/register', data={
        '_csrf_token': csrf(client), 'name': 'Priya', 'email': email,
        'password': 'secure-password-1'
    })

def test_password_change_requires_confirmation_and_minimum_length(client):
    assert register(client, 'password-rules@example.com').status_code == 302
    short = client.post('/profile/password', data={
        '_csrf_token': csrf(client), 'current_password': 'secure-password-1',
        'new_password': 'short', 'confirm_password': 'short'
    })
    assert short.status_code == 302
    mismatch = client.post('/profile/password', data={
        '_csrf_token': csrf(client), 'current_password': 'secure-password-1',
        'new_password': 'new-password-123', 'confirm_password': 'different-password'
    })
    assert mismatch.status_code == 302
    success = client.post('/profile/password', data={
        '_csrf_token': csrf(client), 'current_password': 'secure-password-1',
        'new_password': 'new-password-123', 'confirm_password': 'new-password-123'
    })
    assert success.status_code == 302
    client.post('/auth/logout', data={'_csrf_token': csrf(client)})
    login = client.post('/auth/login', data={
        '_csrf_token': csrf(client), 'email': 'password-rules@example.com',
        'password': 'new-password-123'
    })
    assert login.status_code == 302
