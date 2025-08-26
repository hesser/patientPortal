from app import app, db, Doctor, Patient, Admin
from werkzeug.security import generate_password_hash
from datetime import datetime, timedelta
import random

def initialize_database():
    with app.app_context():
        # Create tables
        db.create_all()
        print("Database tables created")
        
        # Add doctors if they don't exist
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
            print("Added initial doctors")
        
        # Add admin user if it doesn't exist
        if Admin.query.count() == 0:
            admin = Admin(
                username='admin',
                email='admin@example.com',
                password_hash=generate_password_hash('admin123'),
                first_name='Admin',
                last_name='User',
                created_at=datetime.utcnow(),
                role='admin'
            )
            db.session.add(admin)
            db.session.commit()
            print("Added admin user (username: admin, password: admin123)")
        
        # Add a demo patient if none exist
        if Patient.query.count() == 0:
            # Create a demo patient
            demo_patient = Patient(
                username='john_doe',
                email='john.doe@example.com',
                password_hash=generate_password_hash('password123'),
                first_name='John',
                last_name='Doe',
                date_of_birth=datetime(1985, 5, 15).date(),
                phone='555-123-4567',
                created_at=datetime.utcnow() - timedelta(days=30),
                insurance_carrier='Blue Cross',
                insurance_id='BC12345678',
                address_street='123 Main St',
                address_city='Anytown',
                address_state='CA',
                address_zip='90210'
            )
            db.session.add(demo_patient)
            db.session.commit()
            print("Added demo patient (username: john_doe, password: password123)")

if __name__ == "__main__":
    print("Initializing database...")
    initialize_database()
    print("Database initialization complete!")