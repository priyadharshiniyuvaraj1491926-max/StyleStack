def csrf(client):
    with client.session_transaction() as session:
        return session.get('_csrf_token')

def register(client, email):
    client.get('/auth/register')
    return client.post('/auth/register', data={
        '_csrf_token': csrf(client), 'name': 'Priya', 'email': email,
        'password': 'secure-password-1'
    })

def test_login_throttles_after_five_failed_attempts(client):
    assert register(client, 'rate-limit@example.com').status_code == 302
    client.post('/auth/logout', data={'_csrf_token': csrf(client)})
    for attempt in range(5):
        response = client.post('/auth/login', data={
            '_csrf_token': csrf(client), 'email': 'rate-limit@example.com',
            'password': 'incorrect-password'
        })
        assert response.status_code == 401
    blocked = client.post('/auth/login', data={
        '_csrf_token': csrf(client), 'email': 'rate-limit@example.com',
        'password': 'secure-password-1'
    })
    assert blocked.status_code == 429
