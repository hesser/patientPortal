from app import app, db, Admin
from werkzeug.security import generate_password_hash
from datetime import datetime

# Create admin user
with app.app_context():
    # Check if admin already exists
    if not Admin.query.filter_by(username='admin').first():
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
        print("Admin user created successfully!")
    else:
        print("Admin user already exists!")