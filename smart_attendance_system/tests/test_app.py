import pytest
from smart_attendance_system.app import app, db, User

@pytest.fixture
def client():
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    with app.test_client() as client:
        with app.app_context():
            db.create_all()
        yield client
        with app.app_context():
            db.drop_all()

def test_register(client):
    response = client.post('/register', data={'username': 'testuser', 'password': 'password'}, follow_redirects=True)
    assert b'Registration successful!' in response.data

def test_login(client):
    client.post('/register', data={'username': 'testuser', 'password': 'password'}, follow_redirects=True)
    response = client.post('/login', data={'username': 'testuser', 'password': 'password'}, follow_redirects=True)
    assert b'Login successful!' in response.data

def test_logout(client):
    client.post('/register', data={'username': 'testuser', 'password': 'password'}, follow_redirects=True)
    client.post('/login', data={'username': 'testuser', 'password': 'password'}, follow_redirects=True)
    response = client.get('/logout', follow_redirects=True)
    assert b'You have been logged out.' in response.data

def test_create_organization(client):
    client.post('/register', data={'username': 'testuser', 'password': 'password'}, follow_redirects=True)
    client.post('/login', data={'username': 'testuser', 'password': 'password'}, follow_redirects=True)
    response = client.post('/create-organization', data={'name': 'Test Organization'}, follow_redirects=True)
    assert b'Organization created successfully!' in response.data
