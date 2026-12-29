def csrf(client):
    with client.session_transaction() as session: return session.get('_csrf_token')
def register(client,email):
    client.get('/auth/register')
    return client.post('/auth/register',data={'_csrf_token':csrf(client),'name':'Priya','email':email,'password':'secure-password-1'})
def test_wardrobe_create_filter_and_delete(client):
    assert register(client,'wardrobe@example.com').status_code==302
    response=client.post('/wardrobe/new',data={'_csrf_token':csrf(client),'name':'Linen Shirt','item_type':'Top','category':'Casual','colour':'White','season':'Summer','notes':'Lightweight'})
    assert response.status_code==302
    page=client.get('/wardrobe/?q=Linen&category=Casual')
    assert page.status_code==200 and b'Linen Shirt' in page.data
    from app.db import get_db
    with client.application.app_context(): item=get_db().execute('SELECT id FROM clothing_items').fetchone()
    response=client.post(f'/wardrobe/{item[0]}/delete',data={'_csrf_token':csrf(client)})
    assert response.status_code==302 and b'Linen Shirt' not in client.get('/wardrobe/').data

def test_outfit_requires_owned_items(client):
    assert register(client,'outfit@example.com').status_code==302
    client.post('/wardrobe/new',data={'_csrf_token':csrf(client),'name':'Blue Jeans','item_type':'Bottom'})
    from app.db import get_db
    with client.application.app_context(): item=get_db().execute('SELECT id FROM clothing_items').fetchone()
    response=client.post('/outfits/new',data={'_csrf_token':csrf(client),'name':'Everyday','item_ids':[str(item[0])]})
    assert response.status_code==302
    assert b'Everyday' in client.get('/outfits/').data
    response=client.post('/outfits/new',data={'_csrf_token':csrf(client),'name':'Bad','item_ids':['99999']})
    assert response.status_code==403
