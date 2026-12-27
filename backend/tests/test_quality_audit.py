"""Local API regression tests. Chat uses a mock transport: never bills a provider."""
import json
import math
import uuid

import pytest
from fastapi.testclient import TestClient

from app import main
from ml import training

client = TestClient(main.app)
import uuid as _uuid
assert client.post("/api/auth/register",json={"username":"test_"+_uuid.uuid4().hex,"password":"test-password-123"}).status_code==201


@pytest.fixture
def sample_inputs():
    inputs = {}
    for kind in ('crop', 'fertilizer', 'yield'):
        _, metadata = training.load(kind)
        row = training.read_csv(kind)[0].iloc[0]
        inputs[kind] = {
            f: float(row[f]) if f in metadata['bounds'] else str(row[f])
            for f in metadata['features']
        }
    return inputs


@pytest.mark.parametrize('kind', ['crop', 'fertilizer', 'yield'])
def test_real_model_inference_and_persistence(sample_inputs, kind):
    response = client.post(f'/api/predict/{kind}', json={'inputs': sample_inputs[kind]})
    assert response.status_code == 200, response.text
    obj = response.json()
    assert obj['id'] > 0 and obj['type'] == kind
    assert obj['model'] and obj['prediction'] is not None
    assert obj['id'] in [x['id'] for x in client.get('/api/history').json()]
    if kind == 'yield':
        assert math.isfinite(float(obj['prediction']))
        assert 'unspecified' in obj['target_unit']


@pytest.mark.parametrize('kind', ['crop', 'fertilizer', 'yield'])
def test_missing_feature_returns_useful_validation(kind):
    assert client.post(f'/api/predict/{kind}', json={'inputs': {'unexpected': 'value'}}).status_code == 422


@pytest.mark.parametrize('bad', ['NaN', 'Infinity', '-Infinity', True, [], 'not-a-number'])
def test_invalid_numeric_inputs_rejected(sample_inputs, bad):
    inputs = dict(sample_inputs['crop'])
    inputs['Nitrogen'] = bad
    res = client.post('/api/predict/crop', json={'inputs': inputs})
    assert res.status_code == 422, (bad, res.text)


def test_categorical_values_are_checked(sample_inputs):
    inputs = dict(sample_inputs['crop'])
    inputs['District_Name'] = 'Nonexistent district'
    assert client.post('/api/predict/crop', json={'inputs': inputs}).status_code == 422


def test_reports_and_pdf_use_predictions(sample_inputs):
    ids = [client.post(f'/api/predict/{k}', json={'inputs': sample_inputs[k]}).json()['id'] for k in ('crop','fertilizer','yield')]
    report = client.post('/api/reports', json={'prediction_ids': ids})
    assert report.status_code == 200
    rid = report.json()['id']
    assert {p['kind'] for p in report.json()['predictions']} == {'crop', 'fertilizer', 'yield'}
    pdf = client.get(f'/api/reports/{rid}/pdf?language=en')
    assert pdf.status_code == 200
    assert pdf.content.startswith(b'%PDF')
    assert 'application/pdf' in pdf.headers['content-type']
    assert client.get(f'/api/reports/{rid}/pdf?language=invalid').status_code == 422
    assert client.get('/api/reports/99999999').status_code == 404
    assert client.post('/api/reports', json={'prediction_ids':[99999999]}).status_code == 404


def test_admin_requires_token_even_if_env_set(monkeypatch):
    monkeypatch.setenv('ADMIN_TOKEN', 'audit-local-test-secret')
    assert client.post('/api/admin/models/crop/retrain').status_code == 401
    assert client.post('/api/admin/models/crop/retrain',headers={'Authorization':'Bearer wrong'}).status_code == 401
    assert client.get('/api/admin/training-jobs/does-not-exist',headers={'Authorization':'Bearer audit-local-test-secret'}).status_code==404


def test_admin_duplicate_queued_job_blocked(monkeypatch):
    monkeypatch.setenv('ADMIN_TOKEN', 'audit-local-test-secret')
    job_id=uuid.uuid4().hex
    with main.DB() as db:
        db.add(main.TrainingJob(id=job_id,kind='crop',status='queued'))
        db.commit()
    try:
        r=client.post('/api/admin/models/crop/retrain',headers={'Authorization':'Bearer audit-local-test-secret'})
        assert r.status_code==409,r.text
        assert 'queued' in r.json()['detail']
    finally:
        with main.DB() as db:
            db.query(main.TrainingJob).filter_by(id=job_id).delete()
            db.commit()


def test_versioned_metrics_are_kept_in_sync(monkeypatch,tmp_path):
    sav=tmp_path/'saved_models';met=tmp_path/'metrics';sav.mkdir();met.mkdir()
    monkeypatch.setattr(training,'SAV',sav);monkeypatch.setattr(training,'MET',met)
    model={'model':'smoke'}
    info={'best_model':'correct','models':{}}
    training.commit('crop',model,info)
    (met/'crop.json').write_text(json.dumps({'best_model':'stale'}))
    loaded,meta=training.load('crop')
    assert loaded==model
    assert meta['best_model']=='correct'
