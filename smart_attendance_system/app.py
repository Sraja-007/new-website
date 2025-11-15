from flask import Flask, render_template, request, redirect, url_for, flash, session, g
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
import os
import datetime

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
    organizations = db.relationship('Organization', backref='owner', lazy=True)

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

class Organization(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    owner_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    employees = db.relationship('Employee', backref='organization', lazy=True)

class Employee(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    rfid = db.Column(db.String(100), unique=True)
    face_data = db.Column(db.Text)
    organization_id = db.Column(db.Integer, db.ForeignKey('organization.id'), nullable=False)
    attendance_records = db.relationship('Attendance', backref='employee', lazy=True)

class Attendance(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    timestamp = db.Column(db.DateTime, nullable=False, default=datetime.datetime.utcnow)
    employee_id = db.Column(db.Integer, db.ForeignKey('employee.id'), nullable=False)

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
    return render_template('dashboard.html')

@app.route('/organizations')
def organizations():
    if not g.user:
        flash('You need to be logged in to view this page.')
        return redirect(url_for('login'))
    orgs = Organization.query.filter_by(owner_id=g.user.id).all()
    return render_template('organizations.html', organizations=orgs)

@app.route('/create-organization', methods=['GET', 'POST'])
def create_organization():
    if not g.user:
        flash('You need to be logged in to view this page.')
        return redirect(url_for('login'))

    if request.method == 'POST':
        name = request.form['name']
        if Organization.query.filter_by(name=name).first():
            flash('Organization with this name already exists.')
            return redirect(url_for('create_organization'))

        new_org = Organization(name=name, owner_id=g.user.id)
        db.session.add(new_org)
        db.session.commit()
        flash('Organization created successfully!')
        return redirect(url_for('organizations'))

    return render_template('create_organization.html')

@app.route('/organization/<int:org_id>')
def view_organization(org_id):
    if not g.user:
        flash('You need to be logged in to view this page.')
        return redirect(url_for('login'))

    org = Organization.query.get_or_404(org_id)
    if org.owner_id != g.user.id:
        flash('You do not have permission to view this organization.')
        return redirect(url_for('organizations'))

    return render_template('view_organization.html', organization=org)

@app.route('/organization/<int:org_id>/add-employee', methods=['GET', 'POST'])
def add_employee(org_id):
    if not g.user:
        flash('You need to be logged in to view this page.')
        return redirect(url_for('login'))

    org = Organization.query.get_or_404(org_id)
    if org.owner_id != g.user.id:
        flash('You do not have permission to add employees to this organization.')
        return redirect(url_for('organizations'))

    if request.method == 'POST':
        name = request.form['name']
        rfid = request.form['rfid']
        face_data = request.form['face_data']

        if Employee.query.filter_by(rfid=rfid).first():
            flash('Employee with this RFID already exists.')
            return redirect(url_for('add_employee', org_id=org_id))

        new_employee = Employee(name=name, rfid=rfid, face_data=face_data, organization_id=org_id)
        db.session.add(new_employee)
        db.session.commit()
        flash('Employee added successfully!')
        return redirect(url_for('view_organization', org_id=org_id))

    return render_template('add_employee.html', organization=org)

@app.route('/organization/<int:org_id>/attendance')
def view_attendance(org_id):
    if not g.user:
        flash('You need to be logged in to view this page.')
        return redirect(url_for('login'))

    org = Organization.query.get_or_404(org_id)
    if org.owner_id != g.user.id:
        flash('You do not have permission to view this organization.')
        return redirect(url_for('organizations'))

    return render_template('view_attendance.html', organization=org)

@app.route('/check-in/<int:employee_id>', methods=['POST'])
def check_in(employee_id):
    # This is a simulation of a device checking in an employee
    employee = Employee.query.get_or_404(employee_id)
    attendance_record = Attendance(employee_id=employee.id)
    db.session.add(attendance_record)
    db.session.commit()
    flash(f'Successfully checked in {employee.name}')
    return redirect(url_for('view_organization', org_id=employee.organization_id))

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(host='0.0.0.0', port=8080)
