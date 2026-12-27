from fastapi.testclient import TestClient
from app.main import app
import uuid

def test_auth_lifecycle():
    c=TestClient(app)
    data={'username':'test_'+uuid.uuid4().hex,'password':'test-password-123'}
    assert c.get('/api/history').status_code==401
    assert c.post('/api/auth/register',json=data).status_code==201
    assert c.get('/api/auth/me').json()['username']==data['username']
    assert c.get('/api/history').status_code==200
    assert c.post('/api/auth/register',json=data).status_code==409
    assert c.post('/api/auth/logout').status_code==200
    assert c.get('/api/history').status_code==401
    assert c.post('/api/auth/login',json={**data,'password':'wrong-password'}).status_code==401
    assert c.post('/api/auth/login',json=data).status_code==200
