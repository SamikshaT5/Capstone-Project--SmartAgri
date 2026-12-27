from fastapi.testclient import TestClient
from app.main import app
c=TestClient(app)
import uuid as _uuid
assert c.post("/api/auth/register",json={"username":"test_"+_uuid.uuid4().hex,"password":"test-password-123"}).status_code==201
def test_health():assert c.get('/api/health').status_code==200
def test_bad_type():assert c.post('/api/predict/nosuch',json={'inputs':{'x':1}}).status_code==404
def test_chatbot_endpoint_removed():assert c.post('/api/chat',json={'message':'Hello'}).status_code==404
def test_admin_security():assert c.post('/api/admin/models/crop/retrain').status_code==401
def test_options():assert c.get('/api/config/options').status_code==200
def test_report_and_pdf():
 p=c.get('/api/history').json()
 if not p:return
 r=c.post('/api/reports',json={'prediction_ids':[p[0]['id']]});assert r.status_code==200
 rid=r.json()['id'];assert c.get(f'/api/reports/{rid}').status_code==200
 assert c.get(f'/api/reports/{rid}/pdf').status_code==200

def test_empty_predict():assert c.post('/api/predict/crop',json={'inputs':{}}).status_code==422
