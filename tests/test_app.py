import pytest
from app import create_app
@pytest.fixture()
def app(tmp_path):
    return create_app({'TESTING':True,'SECRET_KEY':'test-secret','DATABASE':str(tmp_path/'test.sqlite3'),'UPLOAD_FOLDER':str(tmp_path/'uploads')})
@pytest.fixture()
def client(app): return app.test_client()
def token(client):
    with client.session_transaction() as session: return session.get('_csrf_token')
def test_health(client):
    response=client.get('/health'); assert response.status_code==200; assert response.json['status']=='ok'
def test_register_login_logout_and_protected_route(client):
    client.get('/auth/register'); csrf=token(client)
    response=client.post('/auth/register',data={'_csrf_token':csrf,'name':'Priya','email':'priya@example.com','password':'secure-password-1'})
    assert response.status_code==302 and client.get('/wardrobe/').status_code==200
    client.post('/auth/logout',data={'_csrf_token':token(client)})
    assert client.get('/wardrobe/').status_code==302
    client.get('/auth/login')
    response=client.post('/auth/login',data={'_csrf_token':token(client),'email':'priya@example.com','password':'secure-password-1'})
    assert response.status_code==302

def test_duplicate_email_and_csrf(client):
    client.get('/auth/register'); data={'_csrf_token':token(client),'name':'Priya','email':'same@example.com','password':'secure-password-1'}
    assert client.post('/auth/register',data=data).status_code==302
    client.post('/auth/logout',data={'_csrf_token':token(client)}); client.get('/auth/register'); data['_csrf_token']=token(client)
    assert client.post('/auth/register',data=data).status_code==400
    assert client.post('/auth/register',data={'name':'No CSRF'}).status_code==400
