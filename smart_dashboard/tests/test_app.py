import pytest
from smart_dashboard.app import app, db, User, Website

@pytest.fixture
def client():
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    app.config['WTF_CSRF_ENABLED'] = False
    with app.test_client() as client:
        with app.app_context():
            db.create_all()
            # Create a test user
            test_user = User(username='testuser', password='password')
            db.session.add(test_user)
            db.session.commit()
        yield client
        with app.app_context():
            db.drop_all()

def login(client, username, password):
    return client.post('/login', data=dict(
        username=username,
        password=password
    ), follow_redirects=True)

def logout(client):
    return client.get('/logout', follow_redirects=True)

def test_register(client):
    response = client.post('/register', data={'username': 'newuser', 'password': 'password'}, follow_redirects=True)
    assert b'Registration successful!' in response.data

def test_login_logout(client):
    # Login
    response = login(client, 'testuser', 'password')
    assert b'Login successful!' in response.data

    # Logout
    response = logout(client)
    assert b'You have been logged out.' in response.data

def test_add_website(client):
    login(client, 'testuser', 'password')
    response = client.post('/add-website', data={'url': 'http://example.com'}, follow_redirects=True)
    assert b'Website added successfully!' in response.data
    assert b'http://example.com' in response.data

def test_dashboard(client):
    login(client, 'testuser', 'password')
    response = client.get('/dashboard')
    assert b'Dashboard' in response.data
    assert b'Monitored Websites' in response.data
