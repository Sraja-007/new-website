from flask import Flask, render_template, request, redirect, url_for, flash, session, g
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
import os
import threading

app = Flask(__name__)
# In production, this should be loaded from an environment variable
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'a-more-secure-and-random-secret-key')
basedir = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'site.db')
db = SQLAlchemy(app)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(20), unique=True, nullable=False)
    password_hash = db.Column(db.String(128))
    websites = db.relationship('Website', backref='owner', lazy=True)

    def __init__(self, username, password):
        self.username = username
        self.password_hash = generate_password_hash(password)

    def get_id(self):
        return self.username

    @property
    def is_active(self):
        return True

    @property
    def is_authenticated(self):
        return True

class Website(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    url = db.Column(db.String(200), nullable=False)
    status = db.Column(db.String(20), nullable=False, default='unknown')
    owner_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

@app.before_request
def before_request():
    g.user = None
    if 'user_id' in session:
        user = User.query.filter_by(username=session['user_id']).first()
        if user:
            g.user = user

@app.context_processor
def inject_user():
    return dict(current_user=g.user)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        if User.query.filter_by(username=username).first():
            flash('Username already exists.')
            return redirect(url_for('register'))

        new_user = User(username, password)
        db.session.add(new_user)
        db.session.commit()
        flash('Registration successful! Please log in.')
        return redirect(url_for('login'))

    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = User.query.filter_by(username=username).first()

        if user and check_password_hash(user.password_hash, password):
            session['user_id'] = username
            flash('Login successful!')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password.')

    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('user_id', None)
    flash('You have been logged out.')
    return redirect(url_for('index'))

@app.route('/dashboard')
def dashboard():
    if not g.user:
        flash('You need to be logged in to view this page.')
        return redirect(url_for('login'))

    websites = Website.query.filter_by(owner_id=g.user.id).all()
    return render_template('dashboard.html', websites=websites)

@app.route('/add-website', methods=['GET', 'POST'])
def add_website():
    if not g.user:
        flash('You need to be logged in to add a website.')
        return redirect(url_for('login'))

    if request.method == 'POST':
        url = request.form['url']

        # Simple validation for the URL
        if not url.startswith('http://') and not url.startswith('https://'):
            flash('Invalid URL. Please include http:// or https://')
            return redirect(url_for('add_website'))

        new_website = Website(url=url, owner_id=g.user.id)
        db.session.add(new_website)
        db.session.commit()
        flash('Website added successfully!')
        return redirect(url_for('dashboard'))

    return render_template('add_website.html')

if __name__ == '__main__':
    from .checker import check_websites
    with app.app_context():
        db.create_all()

    checker_thread = threading.Thread(target=check_websites, args=(app,), daemon=True)
    checker_thread.start()

    app.run(host='0.0.0.0', port=8080)
