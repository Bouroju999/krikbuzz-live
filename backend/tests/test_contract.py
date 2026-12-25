from fastapi.testclient import TestClient
from app.main import app

def test_health():
    with TestClient(app) as client:
        assert client.get('/api/health').json() == {'status':'ok'}

def test_demo_match():
    with TestClient(app) as client:
        response=client.get('/api/matches')
        assert response.status_code == 200
        assert any(m['id']=='demo' for m in response.json())

def test_signup_and_login():
    with TestClient(app) as client:
        import uuid
        email=f'{uuid.uuid4().hex}@example.com'
        r=client.post('/api/auth/signup',json={'email':email,'password':'StrongPass123','name':'Test Fan'})
        assert r.status_code==200 and 'token' in r.json()
        r=client.post('/api/auth/login',json={'email':email,'password':'StrongPass123'})
        assert r.status_code==200 and r.json()['user']['role']=='fan'
