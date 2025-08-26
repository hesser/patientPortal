from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify, get_flashed_messages
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from datetime import datetime, timedelta
import os
import logging
from logging.handlers import RotatingFileHandler
import random
from functools import wraps
from flask_wtf.csrf import CSRFProtect

# Initialize Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = 'your_secret_key_here'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:////home/ubuntu/patientPortal/instance/patient_portal.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['WTF_CSRF_ENABLED'] = False  # Temporarily disable CSRF for development

# Initialize SQLAlchemy
db = SQLAlchemy(app)

# Configure logging
if not os.path.exists('logs'):
    os.mkdir('logs')
file_handler = RotatingFileHandler('logs/patient_portal.log', maxBytes=10240, backupCount=10)
file_handler.setFormatter(logging.Formatter(
    '%(asctime)s %(levelname)s: %(message)s [in %(pathname)s:%(lineno)d]'
))
file_handler.setLevel(logging.INFO)
app.logger.addHandler(file_handler)
app.logger.setLevel(logging.INFO)
app.logger.info('Patient Portal startup')

# Models
class Patient(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(120), nullable=False)
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    date_of_birth = db.Column(db.Date, nullable=False)
    phone = db.Column(db.String(20))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # New fields
    ssn = db.Column(db.String(11))  # Format: XXX-XX-XXXX
    insurance_carrier = db.Column(db.String(100))
    insurance_id = db.Column(db.String(50))
    address_street = db.Column(db.String(100))
    address_city = db.Column(db.String(50))
    address_state = db.Column(db.String(2))
    address_zip = db.Column(db.String(10))
    
    appointments = db.relationship('Appointment', backref='patient', lazy=True)
    prescriptions = db.relationship('Prescription', backref='patient', lazy=True)

class Doctor(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    specialty = db.Column(db.String(100), nullable=False)
    appointments = db.relationship('Appointment', backref='doctor', lazy=True)
    prescriptions = db.relationship('Prescription', backref='doctor', lazy=True)

class Appointment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patient.id'), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctor.id'), nullable=False)
    appointment_date = db.Column(db.DateTime, nullable=False)
    status = db.Column(db.String(20), default='scheduled')  # scheduled, completed, cancelled
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Prescription(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patient.id'), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctor.id'), nullable=False)
    medication_name = db.Column(db.String(100), nullable=False)
    dosage = db.Column(db.String(50), nullable=False)
    frequency = db.Column(db.String(50), nullable=False)
    duration = db.Column(db.String(50))
    quantity = db.Column(db.Integer, nullable=False)
    refills_remaining = db.Column(db.Integer, default=0)
    prescribed_date = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), default='active')  # active, completed, cancelled

class Admin(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(120), nullable=False)
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    role = db.Column(db.String(20), default='admin')

# Decorators
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'admin_id' not in session:
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated_function

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'patient_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# Initialize database
def init_db():
    with app.app_context():
        db.create_all()
        app.logger.info('Database tables created')
        
        # Add some doctors if they don't exist
        if Doctor.query.count() == 0:
            doctors = [
                Doctor(name='Dr. John Smith', specialty='Cardiology'),
                Doctor(name='Dr. Sarah Johnson', specialty='Pediatrics'),
                Doctor(name='Dr. Robert Wilson', specialty='Neurology'),
                Doctor(name='Dr. Emily Davis', specialty='Dermatology'),
                Doctor(name='Dr. Michael Brown', specialty='Orthopedics')
            ]
            for doctor in doctors:
                db.session.add(doctor)
            
            db.session.commit()
            app.logger.info('Added initial doctors')

# Admin routes
@app.route('/admin')
def admin_index():
    return redirect(url_for('admin_login'))

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if 'admin_id' in session:
        return redirect(url_for('admin_dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        admin = Admin.query.filter_by(username=username).first()
        if admin and check_password_hash(admin.password_hash, password):
            session['admin_id'] = admin.id
            app.logger.info(f'Admin {username} logged in successfully')
            return redirect(url_for('admin_dashboard'))
        
        app.logger.warning(f'Failed admin login attempt for username: {username}')
        flash('Invalid username or password')
    
    return render_template('admin/login.html')

@app.route('/admin/logout')
def admin_logout():
    if 'admin_id' in session:
        app.logger.info(f'Admin {session["admin_id"]} logged out')
        session.pop('admin_id', None)
    return redirect(url_for('admin_login'))

@app.route('/admin/dashboard')
@admin_required
def admin_dashboard():
    # Get admin data
    admin = Admin.query.get(session['admin_id'])
    
    # Get statistics for dashboard
    patients_count = Patient.query.count()
    appointments_count = Appointment.query.count()
    prescriptions_count = Prescription.query.count()
    doctors_count = Doctor.query.count()
    
    # Get recent patients
    recent_patients = Patient.query.order_by(Patient.created_at.desc()).limit(5).all()
    
    # Get upcoming appointments
    upcoming_appointments = Appointment.query.filter(
        Appointment.appointment_date > datetime.utcnow(),
        Appointment.status == 'scheduled'
    ).order_by(Appointment.appointment_date).limit(5).all()
    
    # Calculate age groups for demographics chart
    today = datetime.utcnow().date()
    age_groups = [0, 0, 0, 0, 0]  # Under 18, 18-30, 31-45, 46-60, Over 60
    
    for patient in Patient.query.all():
        age = (today - patient.date_of_birth).days // 365
        if age < 18:
            age_groups[0] += 1
        elif age <= 30:
            age_groups[1] += 1
        elif age <= 45:
            age_groups[2] += 1
        elif age <= 60:
            age_groups[3] += 1
        else:
            age_groups[4] += 1
    
    # Calculate monthly registrations for chart
    months = []
    monthly_registrations = []
    
    for i in range(6):
        month_date = datetime.utcnow().replace(day=1) - timedelta(days=30*i)
        month_name = month_date.strftime('%b %Y')
        months.insert(0, month_name)
        
        start_date = month_date.replace(day=1)
        if i == 0:
            end_date = datetime.utcnow()
        else:
            if month_date.month == 12:
                end_date = month_date.replace(year=month_date.year+1, month=1, day=1)
            else:
                end_date = month_date.replace(month=month_date.month+1, day=1)
        
        count = Patient.query.filter(
            Patient.created_at >= start_date,
            Patient.created_at < end_date
        ).count()
        
        monthly_registrations.insert(0, count)
    
    return render_template('admin/dashboard.html',
                          admin=admin,
                          patients_count=patients_count,
                          appointments_count=appointments_count,
                          prescriptions_count=prescriptions_count,
                          doctors_count=doctors_count,
                          recent_patients=recent_patients,
                          upcoming_appointments=upcoming_appointments,
                          age_groups=age_groups,
                          months=months,
                          monthly_registrations=monthly_registrations)

@app.route('/admin/patients')
@admin_required
def admin_patients():
    admin = Admin.query.get(session['admin_id'])
    
    # Search and filter functionality
    search = request.args.get('search', '')
    filter_type = request.args.get('filter', 'all')
    page = request.args.get('page', 1, type=int)
    per_page = 10
    
    # Base query
    query = Patient.query
    
    # Apply search
    if search:
        query = query.filter(
            db.or_(
                Patient.first_name.ilike(f'%{search}%'),
                Patient.last_name.ilike(f'%{search}%'),
                Patient.email.ilike(f'%{search}%'),
                Patient.username.ilike(f'%{search}%'),
                db.cast(Patient.id, db.String).like(f'%{search}%')
            )
        )
    
    # Apply filters
    if filter_type == 'new':
        one_month_ago = datetime.utcnow() - timedelta(days=30)
        query = query.filter(Patient.created_at >= one_month_ago)
    elif filter_type == 'with_appointments':
        query = query.join(Appointment).group_by(Patient.id)
    elif filter_type == 'with_prescriptions':
        query = query.join(Prescription).group_by(Patient.id)
    
    # Get paginated results
    patients_pagination = query.order_by(Patient.created_at.desc()).paginate(page=page, per_page=per_page)
    patients = patients_pagination.items
    
    # Calculate stats for display
    total_patients = Patient.query.count()
    
    one_month_ago = datetime.utcnow() - timedelta(days=30)
    new_patients = Patient.query.filter(Patient.created_at >= one_month_ago).count()
    
    active_patients = 0
    for patient in Patient.query.all():
        # Define "active" as having an appointment or prescription in the last 90 days
        ninety_days_ago = datetime.utcnow() - timedelta(days=90)
        
        recent_appointment = Appointment.query.filter(
            Appointment.patient_id == patient.id,
            Appointment.created_at >= ninety_days_ago
        ).first()
        
        recent_prescription = Prescription.query.filter(
            Prescription.patient_id == patient.id,
            Prescription.prescribed_date >= ninety_days_ago
        ).first()
        
        if recent_appointment or recent_prescription:
            active_patients += 1
    
    return render_template('admin/patients.html',
                          admin=admin,
                          patients=patients,
                          page=page,
                          total_pages=patients_pagination.pages,
                          prev_page=patients_pagination.prev_num,
                          next_page=patients_pagination.next_num,
                          new_patients=new_patients,
                          active_patients=active_patients)

@app.route('/admin/patients/<int:patient_id>')
@admin_required
def admin_patient_detail(patient_id):
    admin = Admin.query.get(session['admin_id'])
    patient = Patient.query.get_or_404(patient_id)
    
    # Calculate today for age calculation
    today = datetime.utcnow().date()
    
    # Get patient's last login time (just a placeholder since we don't track this)
    last_login = None
    
    return render_template('admin/patient_detail.html',
                          admin=admin,
                          patient=patient,
                          today=today,
                          last_login=last_login)

# Admin patient management routes
@app.route('/admin/add_patient', methods=['GET', 'POST'])
@admin_required
def admin_add_patient():
    admin = Admin.query.get(session['admin_id'])
    
    if request.method == 'POST':
        # Get form data
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        first_name = request.form.get('first_name')
        last_name = request.form.get('last_name')
        date_of_birth = request.form.get('date_of_birth')
        phone = request.form.get('phone')
        
        # Additional fields
        insurance_carrier = request.form.get('insurance_carrier')
        insurance_id = request.form.get('insurance_id')
        address_street = request.form.get('address_street')
        address_city = request.form.get('address_city')
        address_state = request.form.get('address_state')
        address_zip = request.form.get('address_zip')
        
        # Validate username and email uniqueness
        if Patient.query.filter_by(username=username).first():
            flash('Username already exists')
            return redirect(url_for('admin_add_patient'))
        
        if Patient.query.filter_by(email=email).first():
            flash('Email already exists')
            return redirect(url_for('admin_add_patient'))
        
        # Create new patient
        new_patient = Patient(
            username=username,
            email=email,
            password_hash=generate_password_hash(password),
            first_name=first_name,
            last_name=last_name,
            date_of_birth=datetime.strptime(date_of_birth, '%Y-%m-%d').date(),
            phone=phone,
            insurance_carrier=insurance_carrier,
            insurance_id=insurance_id,
            address_street=address_street,
            address_city=address_city,
            address_state=address_state,
            address_zip=address_zip
        )
        
        db.session.add(new_patient)
        db.session.commit()
        
        app.logger.info(f'Admin {admin.username} created new patient: {username}')
        flash('Patient created successfully')
        return redirect(url_for('admin_patient_detail', patient_id=new_patient.id))
    
    return render_template('admin/add_patient.html', admin=admin)

@app.route('/admin/edit_patient/<int:patient_id>', methods=['GET', 'POST'])
@admin_required
def admin_edit_patient(patient_id):
    admin = Admin.query.get(session['admin_id'])
    patient = Patient.query.get_or_404(patient_id)
    
    if request.method == 'POST':
        # Get form data
        username = request.form.get('username')
        email = request.form.get('email')
        first_name = request.form.get('first_name')
        last_name = request.form.get('last_name')
        date_of_birth = request.form.get('date_of_birth')
        phone = request.form.get('phone')
        
        # Additional fields
        insurance_carrier = request.form.get('insurance_carrier')
        insurance_id = request.form.get('insurance_id')
        address_street = request.form.get('address_street')
        address_city = request.form.get('address_city')
        address_state = request.form.get('address_state')
        address_zip = request.form.get('address_zip')
        
        # Validate username and email uniqueness
        username_exists = Patient.query.filter(Patient.username == username, Patient.id != patient_id).first()
        if username_exists:
            flash('Username already exists')
            return redirect(url_for('admin_edit_patient', patient_id=patient_id))
        
        email_exists = Patient.query.filter(Patient.email == email, Patient.id != patient_id).first()
        if email_exists:
            flash('Email already exists')
            return redirect(url_for('admin_edit_patient', patient_id=patient_id))
        
        # Update patient
        patient.username = username
        patient.email = email
        patient.first_name = first_name
        patient.last_name = last_name
        patient.date_of_birth = datetime.strptime(date_of_birth, '%Y-%m-%d').date()
        patient.phone = phone
        patient.insurance_carrier = insurance_carrier
        patient.insurance_id = insurance_id
        patient.address_street = address_street
        patient.address_city = address_city
        patient.address_state = address_state
        patient.address_zip = address_zip
        
        # Update password if provided
        new_password = request.form.get('password')
        if new_password and new_password.strip():
            patient.password_hash = generate_password_hash(new_password)
        
        db.session.commit()
        
        app.logger.info(f'Admin {admin.username} updated patient: {patient.username}')
        flash('Patient updated successfully')
        return redirect(url_for('admin_patient_detail', patient_id=patient_id))
    
    return render_template('admin/edit_patient.html', admin=admin, patient=patient)

@app.route('/admin/delete_patient/<int:patient_id>', methods=['POST'])
@admin_required
def admin_delete_patient(patient_id):
    admin = Admin.query.get(session['admin_id'])
    patient = Patient.query.get_or_404(patient_id)
    
    # Store patient info for logging
    patient_username = patient.username
    
    # Delete related records (appointments, prescriptions)
    Appointment.query.filter_by(patient_id=patient_id).delete()
    Prescription.query.filter_by(patient_id=patient_id).delete()
    
    # Delete patient
    db.session.delete(patient)
    db.session.commit()
    
    app.logger.info(f'Admin {admin.username} deleted patient: {patient_username}')
    flash('Patient deleted successfully')
    return redirect(url_for('admin_patients'))

@app.route('/admin/appointments')
@admin_required
def admin_appointments():
    admin = Admin.query.get(session['admin_id'])
    
    # Search and filter functionality
    search = request.args.get('search', '')
    filter_type = request.args.get('filter', 'all')
    page = request.args.get('page', 1, type=int)
    per_page = 10
    
    # Base query
    query = Appointment.query
    
    # Apply search
    if search:
        # Join with Patient to search by patient name
        query = query.join(Patient).filter(
            db.or_(
                Patient.first_name.ilike(f'%{search}%'),
                Patient.last_name.ilike(f'%{search}%'),
                db.cast(Appointment.id, db.String).like(f'%{search}%')
            )
        )
    
    # Apply filters
    if filter_type == 'today':
        today = datetime.utcnow().date()
        query = query.filter(
            db.func.date(Appointment.appointment_date) == today
        )
    elif filter_type == 'upcoming':
        now = datetime.utcnow()
        query = query.filter(
            Appointment.appointment_date > now,
            Appointment.status == 'scheduled'
        )
    elif filter_type == 'completed':
        query = query.filter(Appointment.status == 'completed')
    elif filter_type == 'cancelled':
        query = query.filter(Appointment.status == 'cancelled')
    
    # Get statistics
    today_count = Appointment.query.filter(
        db.func.date(Appointment.appointment_date) == datetime.utcnow().date()
    ).count()
    
    upcoming_count = Appointment.query.filter(
        Appointment.appointment_date > datetime.utcnow(),
        Appointment.status == 'scheduled'
    ).count()
    
    completed_count = Appointment.query.filter_by(status='completed').count()
    cancelled_count = Appointment.query.filter_by(status='cancelled').count()
    
    # Get paginated results
    appointments_pagination = query.order_by(Appointment.appointment_date.desc()).paginate(page=page, per_page=per_page)
    appointments = appointments_pagination.items
    
    return render_template('admin/appointments.html',
                         admin=admin,
                         appointments=appointments,
                         today_count=today_count,
                         upcoming_count=upcoming_count,
                         completed_count=completed_count,
                         cancelled_count=cancelled_count,
                         page=page,
                         per_page=per_page,
                         total_pages=appointments_pagination.pages,
                         prev_page=appointments_pagination.prev_num,
                         next_page=appointments_pagination.next_num)

@app.route('/admin/appointments/update-status', methods=['POST'])
@admin_required
def admin_update_appointment_status():
    admin = Admin.query.get(session['admin_id'])
    
    appointment_id = request.form.get('appointment_id')
    new_status = request.form.get('status')
    
    if not appointment_id or not new_status:
        flash('Missing required information', 'danger')
        return redirect(url_for('admin_appointments'))
    
    appointment = Appointment.query.get_or_404(appointment_id)
    
    # Validate status
    if new_status not in ['scheduled', 'completed', 'cancelled']:
        flash('Invalid status value', 'danger')
        return redirect(url_for('admin_appointments'))
    
    # Update status
    appointment.status = new_status
    db.session.commit()
    
    app.logger.info(f'Admin {admin.username} updated appointment {appointment_id} status to {new_status}')
    flash(f'Appointment status updated to {new_status}', 'success')
    
    return redirect(url_for('admin_appointments'))

@app.route('/admin/doctors')
@admin_required
def admin_doctors():
    return "Doctors Admin Page (Not Implemented)"

@app.route('/admin/add_doctor')
@admin_required
def admin_add_doctor():
    return "Add Doctor Page (Not Implemented)"

@app.route('/admin/prescriptions')
@admin_required
def admin_prescriptions():
    admin = Admin.query.get(session['admin_id'])
    
    # Search and filter functionality
    search = request.args.get('search', '')
    filter_type = request.args.get('filter', 'all')
    page = request.args.get('page', 1, type=int)
    per_page = 10
    
    # Base query
    query = Prescription.query
    
    # Apply search
    if search:
        # Join with Patient to search by patient name or medication name
        query = query.join(Patient).filter(
            db.or_(
                Patient.first_name.ilike(f'%{search}%'),
                Patient.last_name.ilike(f'%{search}%'),
                Prescription.medication_name.ilike(f'%{search}%'),
                db.cast(Prescription.id, db.String).like(f'%{search}%')
            )
        )
    
    # Apply filters
    if filter_type == 'active':
        query = query.filter(Prescription.status == 'active')
    elif filter_type == 'completed':
        query = query.filter(Prescription.status == 'completed')
    elif filter_type == 'no_refills':
        query = query.filter(Prescription.refills_remaining == 0, Prescription.status == 'active')
    elif filter_type == 'recent':
        one_week_ago = datetime.utcnow() - timedelta(days=7)
        query = query.filter(Prescription.prescribed_date >= one_week_ago)
    
    # Get statistics
    active_count = Prescription.query.filter_by(status='active').count()
    
    no_refills_count = Prescription.query.filter(
        Prescription.refills_remaining == 0,
        Prescription.status == 'active'
    ).count()
    
    one_week_ago = datetime.utcnow() - timedelta(days=7)
    recent_count = Prescription.query.filter(
        Prescription.prescribed_date >= one_week_ago
    ).count()
    
    completed_count = Prescription.query.filter_by(status='completed').count()
    
    # Get paginated results
    prescriptions_pagination = query.order_by(Prescription.prescribed_date.desc()).paginate(page=page, per_page=per_page)
    prescriptions = prescriptions_pagination.items
    
    return render_template('admin/prescriptions.html',
                         admin=admin,
                         prescriptions=prescriptions,
                         active_count=active_count,
                         no_refills_count=no_refills_count,
                         recent_count=recent_count,
                         completed_count=completed_count,
                         page=page,
                         per_page=per_page,
                         total_pages=prescriptions_pagination.pages,
                         prev_page=prescriptions_pagination.prev_num,
                         next_page=prescriptions_pagination.next_num)

@app.route('/admin/prescriptions/action', methods=['POST'])
@admin_required
def admin_prescription_action():
    admin = Admin.query.get(session['admin_id'])
    
    prescription_id = request.form.get('prescription_id')
    action = request.form.get('action')
    
    if not prescription_id or not action:
        flash('Missing required information', 'danger')
        return redirect(url_for('admin_prescriptions'))
    
    prescription = Prescription.query.get_or_404(prescription_id)
    
    if action == 'refill':
        # Check if refills are available
        if prescription.refills_remaining <= 0:
            flash('No refills remaining for this prescription', 'danger')
            return redirect(url_for('admin_prescriptions'))
        
        # Process refill
        prescription.refills_remaining -= 1
        db.session.commit()
        
        app.logger.info(f'Admin {admin.username} processed refill for prescription {prescription_id}')
        flash(f'Refill processed for {prescription.medication_name}. Remaining refills: {prescription.refills_remaining}', 'success')
    
    elif action == 'complete':
        # Mark as completed
        prescription.status = 'completed'
        db.session.commit()
        
        app.logger.info(f'Admin {admin.username} marked prescription {prescription_id} as completed')
        flash(f'Prescription for {prescription.medication_name} marked as completed', 'success')
    
    elif action == 'reactivate':
        # Reactivate
        prescription.status = 'active'
        db.session.commit()
        
        app.logger.info(f'Admin {admin.username} reactivated prescription {prescription_id}')
        flash(f'Prescription for {prescription.medication_name} reactivated', 'success')
    
    else:
        flash('Invalid action', 'danger')
    
    return redirect(url_for('admin_prescriptions'))

# Patient routes
@app.route('/')
def index():
    """Homepage with links to patient and admin portals"""
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Patient Portal - Home</title>
        <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
        <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css" rel="stylesheet">
        <style>
            body {
                background-color: #f8f9fa;
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            }
            .jumbotron {
                background-color: #fff;
                padding: 2rem;
                border-radius: 0.5rem;
                box-shadow: 0 0.5rem 1rem rgba(0, 0, 0, 0.1);
            }
            .card {
                border: none;
                border-radius: 0.5rem;
                box-shadow: 0 0.25rem 0.5rem rgba(0, 0, 0, 0.1);
                transition: transform 0.3s;
            }
            .card:hover {
                transform: translateY(-5px);
            }
            .patient-card {
                border-top: 4px solid #007bff;
            }
            .admin-card {
                border-top: 4px solid #dc3545;
            }
        </style>
    </head>
    <body>
        <nav class="navbar navbar-expand-lg navbar-dark bg-primary">
            <div class="container">
                <a class="navbar-brand" href="#">
                    <i class="fas fa-hospital me-2"></i>
                    Patient Portal
                </a>
            </div>
        </nav>
        
        <div class="container my-5">
            <div class="jumbotron mb-5 text-center">
                <h1 class="display-4">Welcome to Patient Portal</h1>
                <p class="lead">A comprehensive healthcare management system for patients and administrators.</p>
                <hr class="my-4">
                <p>Access your medical records, appointments, and prescriptions in one place.</p>
            </div>
            
            <div class="row">
                <div class="col-md-6 mb-4">
                    <div class="card patient-card h-100">
                        <div class="card-body text-center">
                            <i class="fas fa-user-circle fa-4x text-primary mb-3"></i>
                            <h3 class="card-title">Patient Portal</h3>
                            <p class="card-text">View your appointments, prescriptions, and personal information.</p>
                            <div class="mt-4">
                                <a href="/login" class="btn btn-primary me-2">Login</a>
                                <a href="/register" class="btn btn-outline-primary">Register</a>
                            </div>
                            <div class="mt-3">
                                <small class="text-muted">Demo account: username="john_doe", password="password123"</small>
                            </div>
                        </div>
                    </div>
                </div>
                
                <div class="col-md-6 mb-4">
                    <div class="card admin-card h-100">
                        <div class="card-body text-center">
                            <i class="fas fa-user-shield fa-4x text-danger mb-3"></i>
                            <h3 class="card-title">Admin Portal</h3>
                            <p class="card-text">Manage patients, appointments, doctors, and prescriptions.</p>
                            <div class="mt-4">
                                <a href="/admin/login" class="btn btn-danger">Admin Login</a>
                            </div>
                            <div class="mt-3">
                                <small class="text-muted">Demo account: username="admin", password="admin123"</small>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
            
            <div class="row mt-4">
                <div class="col-12">
                    <div class="card">
                        <div class="card-body">
                            <h4>API Documentation</h4>
                            <p>The Patient Portal provides a comprehensive API for integration with other systems.</p>
                            <p>Check out the <a href="/api/patients" target="_blank">Patients API</a> and other endpoints.</p>
                            <p>For complete documentation, see the <code>API_DOCUMENTATION.md</code> file.</p>
                        </div>
                    </div>
                </div>
            </div>
        </div>
        
        <footer class="bg-light py-4 mt-5">
            <div class="container text-center">
                <p class="mb-0">&copy; 2025 Patient Portal. All rights reserved.</p>
            </div>
        </footer>
    </body>
    </html>
    """

@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'patient_id' in session:
        return redirect(url_for('dashboard'))
    
    error_message = None
    
    if request.method == 'POST':
        try:
            app.logger.info('Processing login form submission')
            
            # Debug form data
            form_data = request.form.to_dict()
            app.logger.info(f'Form data received: {form_data}')
            
            username = request.form.get('username', '')
            password = request.form.get('password', '')
            
            if not username or not password:
                error_message = 'Username and password are required'
                app.logger.warning('Login attempt with missing username or password')
            else:
                app.logger.info(f'Looking up patient with username: {username}')
                patient = Patient.query.filter_by(username=username).first()
                
                if not patient:
                    error_message = 'Invalid username or password'
                    app.logger.warning(f'Login attempt with non-existent username: {username}')
                else:
                    app.logger.info(f'Found patient: {patient.username}, validating password')
                    
                    if check_password_hash(patient.password_hash, password):
                        # Login successful
                        session['patient_id'] = patient.id
                        app.logger.info(f'Patient {username} logged in successfully')
                        flash('Login successful!', 'success')
                        return redirect(url_for('dashboard'))
                    else:
                        error_message = 'Invalid username or password'
                        app.logger.warning(f'Failed login attempt (password mismatch) for username: {username}')
        
        except Exception as e:
            error_message = f'An error occurred: {str(e)}'
            app.logger.error(f'Login error: {str(e)}')
    
    if error_message:
        flash(error_message, 'danger')
    
    # Create a simple login form that doesn't require CSRF token
    # This version of the form is rendered directly in the route
    login_form = f"""
    <form method="POST" action="{url_for('login')}">
        <div class="mb-3">
            <label for="username" class="form-label">Username</label>
            <input type="text" class="form-control" id="username" name="username" required>
        </div>
        <div class="mb-3">
            <label for="password" class="form-label">Password</label>
            <input type="password" class="form-control" id="password" name="password" required>
        </div>
        <button type="submit" class="btn btn-primary w-100">Login</button>
    </form>
    <div class="mt-3">
        <p>Demo credentials: username="john_doe", password="password123"</p>
    </div>
    """
    
    # Render a simplified login page
    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Login - Patient Portal</title>
        <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    </head>
    <body>
        <div class="container mt-5">
            <div class="row justify-content-center">
                <div class="col-md-6">
                    <div class="card">
                        <div class="card-header">
                            <h4>Patient Login</h4>
                        </div>
                        <div class="card-body">
                            {''.join([f'<div class="alert alert-{category}">{message}</div>' for category, message in get_flashed_messages(with_categories=True)])}
                            {login_form}
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </body>
    </html>
    """

@app.route('/logout')
def logout():
    if 'patient_id' in session:
        app.logger.info(f'Patient {session["patient_id"]} logged out')
        session.pop('patient_id', None)
    return redirect(url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if 'patient_id' in session:
        return redirect(url_for('dashboard'))
    
    error_message = None
    
    if request.method == 'POST':
        try:
            app.logger.info('Processing registration form submission')
            
            # Debug form data
            form_data = request.form.to_dict()
            app.logger.info(f'Form data received: {form_data}')
            
            username = request.form.get('username', '')
            email = request.form.get('email', '')
            password = request.form.get('password', '')
            first_name = request.form.get('first_name', '')
            last_name = request.form.get('last_name', '')
            date_of_birth = request.form.get('date_of_birth', '')
            phone = request.form.get('phone', '')
            
            # Basic validation
            if not username or not email or not password or not first_name or not last_name or not date_of_birth:
                error_message = 'All required fields must be filled'
                app.logger.warning('Registration attempt with missing required fields')
            else:
                # Validate username and email uniqueness
                if Patient.query.filter_by(username=username).first():
                    error_message = 'Username already exists'
                    app.logger.warning(f'Registration attempt with existing username: {username}')
                
                elif Patient.query.filter_by(email=email).first():
                    error_message = 'Email already exists'
                    app.logger.warning(f'Registration attempt with existing email: {email}')
                
                else:
                    try:
                        # Create new patient
                        new_patient = Patient(
                            username=username,
                            email=email,
                            password_hash=generate_password_hash(password),
                            first_name=first_name,
                            last_name=last_name,
                            date_of_birth=datetime.strptime(date_of_birth, '%Y-%m-%d').date(),
                            phone=phone
                        )
                        
                        db.session.add(new_patient)
                        db.session.commit()
                        
                        app.logger.info(f'New patient registered: {username}')
                        flash('Registration successful! You can now log in.', 'success')
                        return redirect(url_for('login'))
                    
                    except ValueError:
                        error_message = 'Invalid date format. Please use YYYY-MM-DD'
                        app.logger.warning(f'Registration attempt with invalid date format: {date_of_birth}')
        
        except Exception as e:
            error_message = f'An error occurred: {str(e)}'
            app.logger.error(f'Registration error: {str(e)}')
    
    if error_message:
        flash(error_message, 'danger')
    
    # Create a simple registration form that doesn't require CSRF token
    # This version of the form is rendered directly in the route
    register_form = f"""
    <form method="POST" action="{url_for('register')}">
        <div class="row">
            <div class="col-md-6 mb-3">
                <label for="first_name" class="form-label">First Name *</label>
                <input type="text" class="form-control" id="first_name" name="first_name" required>
            </div>
            <div class="col-md-6 mb-3">
                <label for="last_name" class="form-label">Last Name *</label>
                <input type="text" class="form-control" id="last_name" name="last_name" required>
            </div>
        </div>
        <div class="mb-3">
            <label for="username" class="form-label">Username *</label>
            <input type="text" class="form-control" id="username" name="username" required>
        </div>
        <div class="mb-3">
            <label for="email" class="form-label">Email *</label>
            <input type="email" class="form-control" id="email" name="email" required>
        </div>
        <div class="mb-3">
            <label for="password" class="form-label">Password *</label>
            <input type="password" class="form-control" id="password" name="password" required>
        </div>
        <div class="mb-3">
            <label for="date_of_birth" class="form-label">Date of Birth *</label>
            <input type="date" class="form-control" id="date_of_birth" name="date_of_birth" required>
        </div>
        <div class="mb-3">
            <label for="phone" class="form-label">Phone Number</label>
            <input type="tel" class="form-control" id="phone" name="phone">
        </div>
        <button type="submit" class="btn btn-primary w-100">Register</button>
    </form>
    <div class="mt-3 text-center">
        <p>Already have an account? <a href="{url_for('login')}">Login here</a></p>
    </div>
    """
    
    # Render a simplified registration page
    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Register - Patient Portal</title>
        <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    </head>
    <body>
        <div class="container mt-5">
            <div class="row justify-content-center">
                <div class="col-md-8">
                    <div class="card">
                        <div class="card-header">
                            <h4>Patient Registration</h4>
                        </div>
                        <div class="card-body">
                            {''.join([f'<div class="alert alert-{category}">{message}</div>' for category, message in get_flashed_messages(with_categories=True)])}
                            {register_form}
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </body>
    </html>
    """

@app.route('/dashboard')
@login_required
def dashboard():
    patient = Patient.query.get(session['patient_id'])
    appointments = Appointment.query.filter_by(patient_id=patient.id).order_by(Appointment.appointment_date.desc()).limit(5).all()
    prescriptions = Prescription.query.filter_by(patient_id=patient.id).order_by(Prescription.prescribed_date.desc()).limit(5).all()
    return render_template('dashboard.html', patient=patient, appointments=appointments, prescriptions=prescriptions)

@app.route('/prescriptions')
@login_required
def prescriptions():
    patient = Patient.query.get(session['patient_id'])
    prescriptions = Prescription.query.filter_by(patient_id=patient.id).order_by(Prescription.prescribed_date.desc()).all()
    return render_template('prescriptions.html', patient=patient, prescriptions=prescriptions)

@app.route('/appointments')
@login_required
def appointments():
    patient = Patient.query.get(session['patient_id'])
    appointments = Appointment.query.filter_by(patient_id=patient.id).order_by(Appointment.appointment_date.desc()).all()
    return render_template('appointments.html', patient=patient, appointments=appointments)

@app.route('/book_appointment', methods=['GET', 'POST'])
@login_required
def book_appointment():
    patient = Patient.query.get(session['patient_id'])
    doctors = Doctor.query.all()
    
    if request.method == 'POST':
        doctor_id = request.form.get('doctor_id')
        
        # Get date and time from the form
        if 'appointment_datetime' in request.form:
            # If using the datetime-local input
            datetime_str = request.form.get('appointment_datetime')
            if datetime_str:
                try:
                    # Parse the standard format from datetime-local input
                    appointment_datetime = datetime.fromisoformat(datetime_str.replace('T', ' '))
                    
                    # Extract date and time strings for flexible parsing fallback
                    appointment_date = appointment_datetime.strftime('%Y-%m-%d')
                    appointment_time = appointment_datetime.strftime('%H:%M')
                except ValueError:
                    # If the datetime-local format fails, split it and try flexible parsing
                    if 'T' in datetime_str:
                        date_part, time_part = datetime_str.split('T')
                        appointment_date = date_part
                        appointment_time = time_part
                    else:
                        appointment_date = request.form.get('appointment_date', '')
                        appointment_time = request.form.get('appointment_time', '')
            else:
                appointment_date = request.form.get('appointment_date', '')
                appointment_time = request.form.get('appointment_time', '')
        else:
            # If using separate date and time inputs
            appointment_date = request.form.get('appointment_date', '')
            appointment_time = request.form.get('appointment_time', '')
        
        # Parse and validate the date with flexible format support
        appointment_datetime = None
        
        # Try to parse the date with various formats
        date_formats = ['%Y-%m-%d', '%d-%m-%Y', '%m-%d-%Y', '%d/%m/%Y', '%m/%d/%Y', '%Y/%m/%d']
        time_formats = ['%H:%M', '%I:%M %p', '%H:%M:%S', '%I:%M:%S %p', '%H.%M', '%I.%M %p']
        
        # Try different date and time format combinations
        for date_fmt in date_formats:
            # First try to parse the date
            try:
                parsed_date = datetime.strptime(appointment_date, date_fmt).date()
                
                # If date parsing succeeds, try different time formats
                for time_fmt in time_formats:
                    try:
                        # Try to parse the time
                        parsed_time = datetime.strptime(appointment_time, time_fmt).time()
                        
                        # If we get here, both date and time parsed successfully
                        # Combine them into a datetime object
                        appointment_datetime = datetime.combine(parsed_date, parsed_time)
                        break
                    except ValueError:
                        continue
                
                # If we found a valid datetime, break the outer loop too
                if appointment_datetime:
                    break
            except ValueError:
                continue
        
        # If we couldn't parse the date and time
        if not appointment_datetime:
            flash('Invalid date or time format. Please use a supported format like YYYY-MM-DD for date and HH:MM or H:MM AM/PM for time.')
            return redirect(url_for('book_appointment'))
            
        # Check if appointment time is valid (during business hours)
        hour = appointment_datetime.hour
        if hour < 9 or hour >= 17:
            flash('Appointments are only available between 9 AM and 5 PM')
            return redirect(url_for('book_appointment'))
        
        # Check if doctor is available at this time
        existing_appointment = Appointment.query.filter(
            Appointment.doctor_id == doctor_id,
            Appointment.appointment_date >= appointment_datetime,
            Appointment.appointment_date < appointment_datetime + timedelta(minutes=30),
            Appointment.status != 'cancelled'
        ).first()
        
        if existing_appointment:
            flash('This time slot is already booked. Please select another time.')
            return redirect(url_for('book_appointment'))
        
        # Create new appointment
        new_appointment = Appointment(
            patient_id=patient.id,
            doctor_id=doctor_id,
            appointment_date=appointment_datetime,
            status='scheduled'
        )
        
        db.session.add(new_appointment)
        db.session.commit()
        
        app.logger.info(f'Patient {patient.username} booked appointment with doctor {doctor_id}')
        flash('Appointment booked successfully!')
        return redirect(url_for('appointments'))
    
    return render_template('book_appointments.html', patient=patient, doctors=doctors)

# API routes
@app.route('/api/patients', methods=['GET'])
def get_patients():
    """Get all patients or search by query parameters"""
    # Get query parameters
    search = request.args.get('search', '')
    limit = request.args.get('limit', 20, type=int)
    offset = request.args.get('offset', 0, type=int)
    
    # Base query
    query = Patient.query
    
    # Apply search if provided
    if search:
        query = query.filter(
            db.or_(
                Patient.first_name.ilike(f'%{search}%'),
                Patient.last_name.ilike(f'%{search}%'),
                Patient.email.ilike(f'%{search}%'),
                Patient.username.ilike(f'%{search}%')
            )
        )
    
    # Get paginated results
    patients_count = query.count()
    patients = query.order_by(Patient.created_at.desc()).limit(limit).offset(offset).all()
    
    # Format response
    patients_data = [{
        'id': patient.id,
        'username': patient.username,
        'email': patient.email,
        'first_name': patient.first_name,
        'last_name': patient.last_name,
        'date_of_birth': patient.date_of_birth.strftime('%Y-%m-%d'),
        'phone': patient.phone,
        'created_at': patient.created_at.isoformat()
    } for patient in patients]
    
    return jsonify({
        'total': patients_count,
        'offset': offset,
        'limit': limit,
        'patients': patients_data
    })

@app.route('/api/patients/<int:patient_id>', methods=['GET'])
def get_patient(patient_id):
    """Get a specific patient by ID"""
    patient = Patient.query.get_or_404(patient_id)
    
    # Calculate age
    today = datetime.utcnow().date()
    age = (today - patient.date_of_birth).days // 365
    
    return jsonify({
        'id': patient.id,
        'username': patient.username,
        'email': patient.email,
        'first_name': patient.first_name,
        'last_name': patient.last_name,
        'date_of_birth': patient.date_of_birth.strftime('%Y-%m-%d'),
        'age': age,
        'phone': patient.phone,
        'insurance_carrier': patient.insurance_carrier,
        'insurance_id': patient.insurance_id,
        'address': {
            'street': patient.address_street,
            'city': patient.address_city,
            'state': patient.address_state,
            'zip': patient.address_zip
        },
        'created_at': patient.created_at.isoformat(),
        'appointment_count': len(patient.appointments),
        'prescription_count': len(patient.prescriptions)
    })

@app.route('/api/patients', methods=['POST'])
def create_patient():
    """Create a new patient"""
    # Check if the request contains JSON data
    if not request.is_json:
        return jsonify({'error': 'Request must be JSON', 'message': 'Please set Content-Type header to application/json and provide a valid JSON body'}), 400
    
    # Retrieve request data
    data = request.json
    app.logger.info(f"Received patient creation request with data: {data}")
    
    # Check for required fields
    required_fields = ['username', 'email', 'password', 'first_name', 'last_name', 'date_of_birth']
    missing_fields = [field for field in required_fields if field not in data or not data[field]]
    
    if missing_fields:
        return jsonify({
            'error': f'Missing required fields: {", ".join(missing_fields)}',
            'message': 'Please provide all required fields',
            'required_fields': required_fields,
            'received_fields': list(data.keys()) if data else []
        }), 400
    
    # Check if username or email already exists
    if Patient.query.filter_by(username=request.json['username']).first():
        return jsonify({'error': 'Username already exists'}), 400
    
    if Patient.query.filter_by(email=request.json['email']).first():
        return jsonify({'error': 'Email already exists'}), 400
    
    # Create new patient
    try:
        # Parse date of birth - support multiple formats
        date_of_birth_str = request.json['date_of_birth']
        date_of_birth = None
        
        # Try different date formats
        date_formats = ['%Y-%m-%d', '%d-%m-%Y', '%m-%d-%Y', '%d/%m/%Y', '%m/%d/%Y', '%Y/%m/%d']
        for fmt in date_formats:
            try:
                date_of_birth = datetime.strptime(date_of_birth_str, fmt).date()
                break
            except ValueError:
                continue
        
        if not date_of_birth:
            return jsonify({
                'error': 'Invalid date format for date_of_birth',
                'message': 'Supported formats: YYYY-MM-DD, DD-MM-YYYY, MM-DD-YYYY, DD/MM/YYYY, MM/DD/YYYY, YYYY/MM/DD'
            }), 400
        
        # Validate date of birth is not in the future
        if date_of_birth > datetime.utcnow().date():
            return jsonify({'error': 'Date of birth cannot be in the future'}), 400
        
        # Create the patient object
        new_patient = Patient(
            username=request.json['username'],
            email=request.json['email'],
            password_hash=generate_password_hash(request.json['password']),
            first_name=request.json['first_name'],
            last_name=request.json['last_name'],
            date_of_birth=date_of_birth,
            phone=request.json.get('phone', None),
            ssn=request.json.get('ssn', None),
            insurance_carrier=request.json.get('insurance_carrier', None),
            insurance_id=request.json.get('insurance_id', None),
            address_street=request.json.get('address_street', None),
            address_city=request.json.get('address_city', None),
            address_state=request.json.get('address_state', None),
            address_zip=request.json.get('address_zip', None)
        )
        
        db.session.add(new_patient)
        db.session.commit()
        
        app.logger.info(f'New patient created via API: {new_patient.username}')
        
        return jsonify({
            'id': new_patient.id,
            'username': new_patient.username,
            'email': new_patient.email,
            'first_name': new_patient.first_name,
            'last_name': new_patient.last_name,
            'date_of_birth': date_of_birth.strftime('%Y-%m-%d'),
            'created_at': new_patient.created_at.isoformat()
        }), 201
    
    except Exception as e:
        db.session.rollback()
        app.logger.error(f'Error creating patient: {str(e)}')
        return jsonify({'error': str(e), 'message': 'An unexpected error occurred'}), 500

@app.route('/api/patients/<int:patient_id>', methods=['PUT'])
def update_patient(patient_id):
    """Update an existing patient"""
    # Check if the request contains JSON data
    if not request.is_json:
        return jsonify({'error': 'Request must be JSON', 'message': 'Please set Content-Type header to application/json and provide a valid JSON body'}), 400
    
    # Log the incoming data for debugging
    app.logger.info(f"Received patient update request for ID {patient_id} with data: {request.json}")
    
    # Find the patient or return 404
    patient = Patient.query.get_or_404(patient_id)
    
    # Get fields to update
    if 'username' in request.json:
        username = request.json['username']
        if not username:
            return jsonify({'error': 'Username cannot be empty'}), 400
            
        username_exists = Patient.query.filter(
            Patient.username == username,
            Patient.id != patient_id
        ).first()
        if username_exists:
            return jsonify({'error': 'Username already exists'}), 400
        patient.username = username
    
    if 'email' in request.json:
        email = request.json['email']
        if not email:
            return jsonify({'error': 'Email cannot be empty'}), 400
            
        email_exists = Patient.query.filter(
            Patient.email == email,
            Patient.id != patient_id
        ).first()
        if email_exists:
            return jsonify({'error': 'Email already exists'}), 400
        patient.email = email
    
    if 'password' in request.json:
        patient.password_hash = generate_password_hash(request.json['password'])
    
    # Update basic fields
    for field in ['first_name', 'last_name', 'phone']:
        if field in request.json:
            setattr(patient, field, request.json[field])
    
    # Update date of birth if provided
    if 'date_of_birth' in request.json:
        # Parse date of birth - support multiple formats
        date_of_birth_str = request.json['date_of_birth']
        date_of_birth = None
        
        # Try different date formats
        date_formats = ['%Y-%m-%d', '%d-%m-%Y', '%m-%d-%Y', '%d/%m/%Y', '%m/%d/%Y', '%Y/%m/%d']
        for fmt in date_formats:
            try:
                date_of_birth = datetime.strptime(date_of_birth_str, fmt).date()
                break
            except ValueError:
                continue
        
        if not date_of_birth:
            return jsonify({
                'error': 'Invalid date format for date_of_birth',
                'message': 'Supported formats: YYYY-MM-DD, DD-MM-YYYY, MM-DD-YYYY, DD/MM/YYYY, MM/DD/YYYY, YYYY/MM/DD'
            }), 400
        
        # Validate date of birth is not in the future
        if date_of_birth > datetime.utcnow().date():
            return jsonify({'error': 'Date of birth cannot be in the future'}), 400
            
        # Update the date of birth
        patient.date_of_birth = date_of_birth
    
    # Update insurance fields
    for field in ['insurance_carrier', 'insurance_id']:
        if field in request.json:
            setattr(patient, field, request.json[field])
    
    # Update address fields
    if 'address' in request.json:
        address = request.json['address']
        if 'street' in address:
            patient.address_street = address['street']
        if 'city' in address:
            patient.address_city = address['city']
        if 'state' in address:
            patient.address_state = address['state']
        if 'zip' in address:
            patient.address_zip = address['zip']
    
    try:
        db.session.commit()
        app.logger.info(f'Patient {patient.id} updated via API')
        
        return jsonify({
            'id': patient.id,
            'username': patient.username,
            'email': patient.email,
            'first_name': patient.first_name,
            'last_name': patient.last_name,
            'date_of_birth': patient.date_of_birth.strftime('%Y-%m-%d'),
            'updated_at': datetime.utcnow().isoformat(),
            'message': 'Patient updated successfully'
        })
    
    except Exception as e:
        db.session.rollback()
        app.logger.error(f'Error updating patient: {str(e)}')
        return jsonify({
            'error': str(e), 
            'message': 'An unexpected error occurred while updating the patient',
            'patient_id': patient_id
        }), 500

@app.route('/api/patients/<int:patient_id>', methods=['DELETE'])
def delete_patient(patient_id):
    """Delete a patient"""
    patient = Patient.query.get_or_404(patient_id)
    
    try:
        # Delete related records
        Appointment.query.filter_by(patient_id=patient_id).delete()
        Prescription.query.filter_by(patient_id=patient_id).delete()
        
        # Store patient info for the response
        patient_data = {
            'id': patient.id,
            'username': patient.username,
            'email': patient.email
        }
        
        # Delete patient
        db.session.delete(patient)
        db.session.commit()
        
        app.logger.info(f'Patient {patient_id} deleted via API')
        
        return jsonify({
            'message': 'Patient deleted successfully',
            'patient': patient_data
        })
    
    except Exception as e:
        db.session.rollback()
        app.logger.error(f'Error deleting patient: {str(e)}')
        return jsonify({'error': str(e)}), 500

@app.route('/api/appointments', methods=['GET'])
def get_appointments():
    """Get all appointments or filter by patient_id"""
    patient_id = request.args.get('patient_id', type=int)
    status = request.args.get('status')
    limit = request.args.get('limit', 20, type=int)
    offset = request.args.get('offset', 0, type=int)
    
    # Base query
    query = Appointment.query
    
    # Apply filters
    if patient_id:
        query = query.filter_by(patient_id=patient_id)
    
    if status:
        query = query.filter_by(status=status)
    
    # Get paginated results
    appointments_count = query.count()
    appointments = query.order_by(Appointment.appointment_date.desc()).limit(limit).offset(offset).all()
    
    # Format response
    appointments_data = [{
        'id': appointment.id,
        'patient_id': appointment.patient_id,
        'patient_name': f"{appointment.patient.first_name} {appointment.patient.last_name}",
        'doctor_id': appointment.doctor_id,
        'doctor_name': appointment.doctor.name,
        'doctor_specialty': appointment.doctor.specialty,
        'appointment_date': appointment.appointment_date.isoformat(),
        'status': appointment.status,
        'notes': appointment.notes,
        'created_at': appointment.created_at.isoformat()
    } for appointment in appointments]
    
    return jsonify({
        'total': appointments_count,
        'offset': offset,
        'limit': limit,
        'appointments': appointments_data
    })

@app.route('/api/appointments', methods=['POST'])
def create_appointment():
    """Create a new appointment with requested specialty and date/time"""
    # Check if request has JSON data
    if not request.is_json:
        return jsonify({'error': 'Request must be JSON', 'message': 'Please set Content-Type header to application/json and provide a valid JSON body'}), 400
    
    # Extract and validate required fields
    required_fields = ['patient_id', 'requested_specialty', 'requested_date', 'requested_time']
    missing_fields = [field for field in required_fields if field not in request.json or not request.json[field]]
    
    if missing_fields:
        return jsonify({
            'error': f'Missing required fields: {", ".join(missing_fields)}',
            'message': 'Please provide all required fields',
            'required_fields': required_fields,
            'received_fields': list(request.json.keys()) if request.json else []
        }), 400
    
    # Log the request for debugging
    app.logger.info(f"Received appointment creation request with data: {request.json}")
    
    try:
        patient_id = request.json['patient_id']
        requested_specialty = request.json['requested_specialty']
        requested_date = request.json['requested_date']
        requested_time = request.json['requested_time']
        notes = request.json.get('notes', '')
        
        # Validate patient exists
        patient = Patient.query.get(patient_id)
        if not patient:
            return jsonify({'error': f'Patient with ID {patient_id} not found'}), 404
        
        # Parse and validate the date with flexible format support
        appointment_datetime = None
        
        # Try to parse the date with various formats
        date_formats = ['%Y-%m-%d', '%d-%m-%Y', '%m-%d-%Y', '%d/%m/%Y', '%m/%d/%Y', '%Y/%m/%d']
        time_formats = ['%H:%M', '%I:%M %p', '%H:%M:%S', '%I:%M:%S %p', '%H.%M', '%I.%M %p']
        
        # Try different date and time format combinations
        for date_fmt in date_formats:
            # First try to parse the date
            try:
                parsed_date = datetime.strptime(requested_date, date_fmt).date()
                
                # If date parsing succeeds, try different time formats
                for time_fmt in time_formats:
                    try:
                        # Try to parse the time
                        parsed_time = datetime.strptime(requested_time, time_fmt).time()
                        
                        # If we get here, both date and time parsed successfully
                        # Combine them into a datetime object
                        appointment_datetime = datetime.combine(parsed_date, parsed_time)
                        break
                    except ValueError:
                        continue
                
                # If we found a valid datetime, break the outer loop too
                if appointment_datetime:
                    break
            except ValueError:
                continue
        
        # If we couldn't parse the date and time
        if not appointment_datetime:
            return jsonify({
                'error': 'Invalid date or time format',
                'message': 'Could not parse the provided date and time',
                'supported_date_formats': [
                    'YYYY-MM-DD (e.g., 2023-05-15)',
                    'DD-MM-YYYY (e.g., 15-05-2023)',
                    'MM-DD-YYYY (e.g., 05-15-2023)',
                    'DD/MM/YYYY (e.g., 15/05/2023)',
                    'MM/DD/YYYY (e.g., 05/15/2023)',
                    'YYYY/MM/DD (e.g., 2023/05/15)'
                ],
                'supported_time_formats': [
                    'HH:MM (e.g., 14:30)',
                    'HH:MM:SS (e.g., 14:30:00)',
                    'HH.MM (e.g., 14.30)',
                    'h:MM AM/PM (e.g., 2:30 PM)',
                    'h:MM:SS AM/PM (e.g., 2:30:00 PM)',
                    'h.MM AM/PM (e.g., 2.30 PM)'
                ],
                'provided_date': requested_date,
                'provided_time': requested_time
            }), 400
            
        # Check if appointment time is in the past
        if appointment_datetime < datetime.utcnow():
            return jsonify({'error': 'Cannot schedule an appointment in the past'}), 400
        
        # Check if appointment time is valid (during business hours 9 AM to 5 PM)
        hour = appointment_datetime.hour
        if hour < 9 or hour >= 17:
            return jsonify({'error': 'Appointments are only available between 9 AM and 5 PM'}), 400
        
        # Check if the day is a weekend (Saturday=5, Sunday=6)
        if appointment_datetime.weekday() >= 5:
            return jsonify({'error': 'Appointments are not available on weekends'}), 400
        
        # Find a doctor with the requested specialty
        doctor = Doctor.query.filter_by(specialty=requested_specialty).first()
        if not doctor:
            # If no doctor with the exact specialty, look for similar specialties
            similar_doctors = Doctor.query.filter(Doctor.specialty.ilike(f'%{requested_specialty}%')).all()
            if similar_doctors:
                # Get the first matching doctor
                doctor = similar_doctors[0]
                message = f'No doctor with exact specialty "{requested_specialty}" found. Assigned to {doctor.name} ({doctor.specialty})'
            else:
                # If no similar specialty found, assign to a general doctor
                doctor = Doctor.query.first()
                if not doctor:
                    return jsonify({'error': 'No doctors available in the system'}), 400
                message = f'No doctor with specialty "{requested_specialty}" found. Assigned to {doctor.name} ({doctor.specialty})'
        else:
            message = f'Appointment scheduled with {doctor.name}'
        
        # Check if doctor is available at this time
        existing_appointment = Appointment.query.filter(
            Appointment.doctor_id == doctor.id,
            Appointment.appointment_date >= appointment_datetime,
            Appointment.appointment_date < appointment_datetime + timedelta(minutes=30),
            Appointment.status != 'cancelled'
        ).first()
        
        if existing_appointment:
            return jsonify({
                'error': 'This time slot is already booked',
                'suggestion': 'Please try another time or date'
            }), 409  # 409 Conflict
        
        # Create new appointment
        new_appointment = Appointment(
            patient_id=patient_id,
            doctor_id=doctor.id,
            appointment_date=appointment_datetime,
            status='scheduled',
            notes=notes,
            created_at=datetime.utcnow()
        )
        
        db.session.add(new_appointment)
        db.session.commit()
        
        app.logger.info(f'New appointment created via API for patient {patient_id} with doctor {doctor.id}')
        
        return jsonify({
            'id': new_appointment.id,
            'patient': {
                'id': patient.id,
                'name': f"{patient.first_name} {patient.last_name}"
            },
            'doctor': {
                'id': doctor.id,
                'name': doctor.name,
                'specialty': doctor.specialty
            },
            'appointment_date': appointment_datetime.isoformat(),
            'status': 'scheduled',
            'notes': notes,
            'message': message,
            'created_at': new_appointment.created_at.isoformat()
        }), 201
    
    except Exception as e:
        db.session.rollback()
        app.logger.error(f'Error creating appointment: {str(e)}')
        return jsonify({'error': str(e)}), 500

@app.route('/api/appointments/<int:appointment_id>', methods=['GET'])
def get_appointment(appointment_id):
    """Get a specific appointment by ID"""
    appointment = Appointment.query.get_or_404(appointment_id)
    
    return jsonify({
        'id': appointment.id,
        'patient': {
            'id': appointment.patient_id,
            'name': f"{appointment.patient.first_name} {appointment.patient.last_name}",
            'email': appointment.patient.email
        },
        'doctor': {
            'id': appointment.doctor_id,
            'name': appointment.doctor.name,
            'specialty': appointment.doctor.specialty
        },
        'appointment_date': appointment.appointment_date.isoformat(),
        'status': appointment.status,
        'notes': appointment.notes,
        'created_at': appointment.created_at.isoformat()
    })

@app.route('/api/appointments/<int:appointment_id>', methods=['PUT'])
def update_appointment(appointment_id):
    """Update an existing appointment"""
    # Check if the request contains JSON data
    if not request.is_json:
        return jsonify({'error': 'Request must be JSON', 'message': 'Please set Content-Type header to application/json and provide a valid JSON body'}), 400
    
    # Log the incoming data for debugging
    app.logger.info(f"Received appointment update request for ID {appointment_id} with data: {request.json}")
    
    # Find the appointment or return 404
    appointment = Appointment.query.get_or_404(appointment_id)
    
    # Process update fields
    data = request.json
    
    # Update doctor if provided
    if 'doctor_id' in data:
        doctor_id = data['doctor_id']
        doctor = Doctor.query.get(doctor_id)
        if not doctor:
            return jsonify({'error': f'Doctor with ID {doctor_id} not found'}), 404
        appointment.doctor_id = doctor_id
    
    # Update status if provided
    if 'status' in data:
        status = data['status']
        if status not in ['scheduled', 'completed', 'cancelled']:
            return jsonify({'error': 'Invalid status value. Must be one of: scheduled, completed, cancelled'}), 400
        appointment.status = status
    
    # Update notes if provided
    if 'notes' in data:
        appointment.notes = data['notes']
    
    # Update appointment date if provided
    if 'appointment_date' in data or ('requested_date' in data and 'requested_time' in data):
        appointment_datetime = None
        
        # If a complete appointment_date is provided (ISO format)
        if 'appointment_date' in data:
            try:
                appointment_datetime = datetime.fromisoformat(data['appointment_date'].replace('Z', '+00:00'))
            except ValueError:
                pass
        
        # If separate date and time are provided
        if not appointment_datetime and 'requested_date' in data and 'requested_time' in data:
            requested_date = data['requested_date']
            requested_time = data['requested_time']
            
            # Try to parse the date with various formats
            date_formats = ['%Y-%m-%d', '%d-%m-%Y', '%m-%d-%Y', '%d/%m/%Y', '%m/%d/%Y', '%Y/%m/%d']
            time_formats = ['%H:%M', '%I:%M %p', '%H:%M:%S', '%I:%M:%S %p', '%H.%M', '%I.%M %p']
            
            # Try different date and time format combinations
            for date_fmt in date_formats:
                # First try to parse the date
                try:
                    parsed_date = datetime.strptime(requested_date, date_fmt).date()
                    
                    # If date parsing succeeds, try different time formats
                    for time_fmt in time_formats:
                        try:
                            # Try to parse the time
                            parsed_time = datetime.strptime(requested_time, time_fmt).time()
                            
                            # If we get here, both date and time parsed successfully
                            # Combine them into a datetime object
                            appointment_datetime = datetime.combine(parsed_date, parsed_time)
                            break
                        except ValueError:
                            continue
                    
                    # If we found a valid datetime, break the outer loop too
                    if appointment_datetime:
                        break
                except ValueError:
                    continue
        
        # If we couldn't parse the date and time
        if not appointment_datetime:
            return jsonify({
                'error': 'Invalid date or time format',
                'message': 'Could not parse the provided date and time',
                'supported_date_formats': [
                    'YYYY-MM-DD (e.g., 2023-05-15)',
                    'DD-MM-YYYY (e.g., 15-05-2023)',
                    'MM-DD-YYYY (e.g., 05-15-2023)',
                    'DD/MM/YYYY (e.g., 15/05/2023)',
                    'MM/DD/YYYY (e.g., 05/15/2023)',
                    'YYYY/MM/DD (e.g., 2023/05/15)'
                ],
                'supported_time_formats': [
                    'HH:MM (e.g., 14:30)',
                    'HH:MM:SS (e.g., 14:30:00)',
                    'HH.MM (e.g., 14.30)',
                    'h:MM AM/PM (e.g., 2:30 PM)',
                    'h:MM:SS AM/PM (e.g., 2:30:00 PM)',
                    'h.MM AM/PM (e.g., 2.30 PM)'
                ],
                'provided_date': data.get('requested_date', data.get('appointment_date', '')),
                'provided_time': data.get('requested_time', '')
            }), 400
            
        # Check if appointment time is in the past
        if appointment_datetime < datetime.utcnow():
            return jsonify({'error': 'Cannot schedule an appointment in the past'}), 400
        
        # Check if appointment time is valid (during business hours 9 AM to 5 PM)
        hour = appointment_datetime.hour
        if hour < 9 or hour >= 17:
            return jsonify({'error': 'Appointments are only available between 9 AM and 5 PM'}), 400
        
        # Check if the day is a weekend (Saturday=5, Sunday=6)
        if appointment_datetime.weekday() >= 5:
            return jsonify({'error': 'Appointments are not available on weekends'}), 400
        
        # Check if doctor is available at this time
        doctor_id = appointment.doctor_id
        if 'doctor_id' in data:
            doctor_id = data['doctor_id']
            
        existing_appointment = Appointment.query.filter(
            Appointment.doctor_id == doctor_id,
            Appointment.id != appointment_id,  # Exclude the current appointment
            Appointment.appointment_date >= appointment_datetime,
            Appointment.appointment_date < appointment_datetime + timedelta(minutes=30),
            Appointment.status != 'cancelled'
        ).first()
        
        if existing_appointment:
            return jsonify({
                'error': 'This time slot is already booked',
                'suggestion': 'Please try another time or date'
            }), 409  # 409 Conflict
        
        # Update the appointment date
        appointment.appointment_date = appointment_datetime
    
    try:
        db.session.commit()
        app.logger.info(f'Appointment {appointment_id} updated via API')
        
        return jsonify({
            'id': appointment.id,
            'patient': {
                'id': appointment.patient_id,
                'name': f"{appointment.patient.first_name} {appointment.patient.last_name}"
            },
            'doctor': {
                'id': appointment.doctor_id,
                'name': appointment.doctor.name,
                'specialty': appointment.doctor.specialty
            },
            'appointment_date': appointment.appointment_date.isoformat(),
            'status': appointment.status,
            'notes': appointment.notes,
            'message': 'Appointment updated successfully'
        })
    
    except Exception as e:
        db.session.rollback()
        app.logger.error(f'Error updating appointment: {str(e)}')
        return jsonify({
            'error': str(e), 
            'message': 'An unexpected error occurred while updating the appointment',
            'appointment_id': appointment_id
        }), 500

@app.route('/api/appointments/<int:appointment_id>/cancel', methods=['POST'])
def cancel_appointment(appointment_id):
    """Cancel an existing appointment"""
    appointment = Appointment.query.get_or_404(appointment_id)
    
    # Check if appointment is already cancelled
    if appointment.status == 'cancelled':
        return jsonify({
            'message': 'Appointment is already cancelled',
            'appointment_id': appointment_id
        })
    
    # Check if appointment is in the past
    if appointment.appointment_date < datetime.utcnow():
        return jsonify({
            'error': 'Cannot cancel a past appointment',
            'message': 'This appointment has already occurred'
        }), 400
    
    # Get optional reason from request
    reason = None
    if request.is_json:
        reason = request.json.get('reason', None)
    
    # Update the appointment status
    appointment.status = 'cancelled'
    
    # Add reason to notes if provided
    if reason:
        if appointment.notes:
            appointment.notes = f"{appointment.notes}\n\nCancellation reason: {reason}"
        else:
            appointment.notes = f"Cancellation reason: {reason}"
    
    try:
        db.session.commit()
        app.logger.info(f'Appointment {appointment_id} cancelled via API')
        
        return jsonify({
            'id': appointment.id,
            'patient': {
                'id': appointment.patient_id,
                'name': f"{appointment.patient.first_name} {appointment.patient.last_name}"
            },
            'appointment_date': appointment.appointment_date.isoformat(),
            'status': 'cancelled',
            'message': 'Appointment cancelled successfully'
        })
    
    except Exception as e:
        db.session.rollback()
        app.logger.error(f'Error cancelling appointment: {str(e)}')
        return jsonify({
            'error': str(e), 
            'message': 'An unexpected error occurred while cancelling the appointment',
            'appointment_id': appointment_id
        }), 500

@app.route('/api/doctors', methods=['GET'])
def get_doctors():
    """Get all doctors"""
    doctors = Doctor.query.all()
    
    doctors_data = [{
        'id': doctor.id,
        'name': doctor.name,
        'specialty': doctor.specialty,
        'appointment_count': len(doctor.appointments)
    } for doctor in doctors]
    
    return jsonify({
        'total': len(doctors_data),
        'doctors': doctors_data
    })

@app.route('/api/auth/login', methods=['POST'])
def api_login():
    """Authenticate a user and return a token"""
    if not request.json or 'username' not in request.json or 'password' not in request.json:
        return jsonify({'error': 'Missing username or password'}), 400
    
    username = request.json['username']
    password = request.json['password']
    
    # Check for patient login
    patient = Patient.query.filter_by(username=username).first()
    if patient and check_password_hash(patient.password_hash, password):
        return jsonify({
            'token': 'patient_demo_token',  # This is a placeholder. In a real app, use JWT or similar
            'user_id': patient.id,
            'username': patient.username,
            'role': 'patient',
            'name': f"{patient.first_name} {patient.last_name}"
        })
    
    # Check for admin login
    admin = Admin.query.filter_by(username=username).first()
    if admin and check_password_hash(admin.password_hash, password):
        return jsonify({
            'token': 'admin_demo_token',  # This is a placeholder. In a real app, use JWT or similar
            'user_id': admin.id,
            'username': admin.username,
            'role': 'admin',
            'name': f"{admin.first_name} {admin.last_name}"
        })
    
    return jsonify({'error': 'Invalid username or password'}), 401

@app.route('/api/patients/lookup', methods=['POST'])
def lookup_patient_by_phone():
    """
    Look up a patient by phone number and return their information along with
    appointment and prescription IDs for further processing.
    This endpoint is useful for integration with phone systems or CRMs.
    """
    # Validate request
    if not request.json or 'phone_number' not in request.json:
        return jsonify({'error': 'Missing phone_number in request'}), 400
    
    phone_number = request.json['phone_number']
    
    # Sanitize phone number - remove common separators
    sanitized_phone = phone_number.replace('-', '').replace(' ', '').replace('(', '').replace(')', '').replace('+', '')
    
    # Define matching patterns for flexible phone lookup
    # This allows matching different phone formats like 555-123-4567, (555) 123-4567, etc.
    patterns = [
        phone_number,  # Original format
        sanitized_phone,  # Sanitized format
        f"{sanitized_phone[-10:]}"  # Last 10 digits (US format)
    ]
    
    # Try to find patient with any of the phone patterns
    patient = None
    for pattern in patterns:
        # Check if pattern is not empty to avoid SQL errors
        if pattern:
            # Look for pattern as-is or within the stored phone number
            matches = Patient.query.filter(
                db.or_(
                    Patient.phone == pattern,
                    Patient.phone.like(f"%{pattern}%")
                )
            ).all()
            
            if matches:
                # Use the first match
                patient = matches[0]
                break
    
    if not patient:
        return jsonify({
            'found': False,
            'message': 'No patient found with the provided phone number'
        }), 404
    
    # Get recent appointments
    recent_appointments = Appointment.query.filter_by(patient_id=patient.id).order_by(
        Appointment.appointment_date.desc()
    ).limit(3).all()
    
    appointment_data = [{
        'id': appt.id,
        'doctor_name': appt.doctor.name,
        'date': appt.appointment_date.strftime('%Y-%m-%d'),
        'time': appt.appointment_date.strftime('%H:%M'),
        'status': appt.status
    } for appt in recent_appointments]
    
    # Get recent prescriptions
    recent_prescriptions = Prescription.query.filter_by(patient_id=patient.id).order_by(
        Prescription.prescribed_date.desc()
    ).limit(3).all()
    
    prescription_data = [{
        'id': rx.id,
        'medication': rx.medication_name,
        'prescribed_date': rx.prescribed_date.strftime('%Y-%m-%d'),
        'status': rx.status
    } for rx in recent_prescriptions]
    
    # Format patient data for response
    # Use masked SSN for security
    masked_ssn = None
    if patient.ssn:
        # Only show last 4 digits, rest are masked with X
        ssn_parts = patient.ssn.split('-') if '-' in patient.ssn else [patient.ssn]
        if len(ssn_parts) == 3:  # Format: XXX-XX-XXXX
            masked_ssn = f"XXX-XX-{ssn_parts[2]}"
        else:  # Any other format, just show last 4
            masked_ssn = f"XXX-XX-{patient.ssn[-4:]}" if len(patient.ssn) >= 4 else "XXX-XX-XXXX"
    
    # Calculate patient age
    today = datetime.utcnow().date()
    age = (today - patient.date_of_birth).days // 365
    
    # Create a comprehensive response
    response = {
        'found': True,
        'patient': {
            'id': patient.id,
            'name': f"{patient.first_name} {patient.last_name}",
            'date_of_birth': patient.date_of_birth.strftime('%Y-%m-%d'),
            'age': age,
            'phone': patient.phone,
            'email': patient.email,
            'masked_ssn': masked_ssn,
            'address': {
                'street': patient.address_street,
                'city': patient.address_city,
                'state': patient.address_state,
                'zip': patient.address_zip
            } if patient.address_street else None,
            'insurance': {
                'carrier': patient.insurance_carrier,
                'id': patient.insurance_id
            } if patient.insurance_carrier else None
        },
        'appointments': {
            'count': len(recent_appointments),
            'recent': appointment_data,
            'next_appointment': appointment_data[0] if appointment_data and appointment_data[0]['status'] == 'scheduled' else None
        },
        'prescriptions': {
            'count': len(recent_prescriptions),
            'recent': prescription_data,
            'active': [rx for rx in prescription_data if rx['status'] == 'active']
        }
    }
    
    app.logger.info(f'Patient lookup by phone successful for patient ID: {patient.id}')
    return jsonify(response)

# Error handlers
@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_server_error(e):
    app.logger.error(f'Server error: {str(e)}')
    return render_template('500.html'), 500