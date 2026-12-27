from fastapi.testclient import TestClient
from app.main import app, DB, Prediction
import uuid, json

def test_private_history_and_reports():
    a,b=TestClient(app),TestClient(app)
    email=uuid.uuid4().hex+'@example.com'
    credentials={'username':email,'password':'test-password-123'}
    assert a.post('/api/auth/register',json=credentials).status_code==201
    assert b.post('/api/auth/register',json={**credentials,'username':uuid.uuid4().hex}).status_code==201
    assert a.get('/api/history').json()==[]
    with DB() as s:
        row=Prediction(owner=email,kind='crop',inputs='{}',result=json.dumps({'prediction':'rice'}));s.add(row);s.commit();pid=row.id
    assert a.get('/api/history').json()[0]['id']==pid
    assert b.get('/api/history').json()==[]
    assert b.post('/api/reports',json={'prediction_ids':[pid]}).status_code==404
    r=a.post('/api/reports',json={'prediction_ids':[pid]});assert r.status_code==200
    rid=r.json()['id']
    assert a.get(f'/api/reports/{rid}/pdf').status_code==200
    assert b.get('/api/reports').json()==[]
    assert b.get(f'/api/reports/{rid}').status_code==404
    assert b.get(f'/api/reports/{rid}/pdf').status_code==404
    assert a.post('/api/auth/logout').status_code==200
    assert a.post('/api/auth/login',json={**credentials,'username':' '+email.upper()+' '}).status_code==200
    assert a.get('/api/history').json()[0]['id']==pid
