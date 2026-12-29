def csrf(client):
    with client.session_transaction() as session: return session.get('_csrf_token')
def test_profile_update_and_wishlist_flow(client):
    client.get('/auth/register')
    response=client.post('/auth/register',data={'_csrf_token':csrf(client),'name':'Priya','email':'profile@example.com','password':'secure-password-1'})
    assert response.status_code==302
    response=client.post('/profile/',data={'_csrf_token':csrf(client),'name':'Priya Y','email':'profile@example.com'})
    assert response.status_code==302
    page=client.get('/profile/')
    assert page.status_code==200 and b'Priya Y' in page.data
    response=client.post('/wishlist/',data={'_csrf_token':csrf(client),'name':'Canvas tote','notes':'Neutral colour'})
    assert response.status_code==302
    page=client.get('/wishlist/')
    assert page.status_code==200 and b'Canvas tote' in page.data
    from app.db import get_db
    with client.application.app_context(): item=get_db().execute('SELECT id FROM wishlist').fetchone()
    response=client.post(f'/wishlist/{item[0]}/delete',data={'_csrf_token':csrf(client)})
    assert response.status_code==302
