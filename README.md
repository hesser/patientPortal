# Patient Portal Application

A comprehensive healthcare management system built with Flask, providing both patient and administrative interfaces for managing appointments, prescriptions, and medical records.

## Features

### Patient Portal
- **User Authentication**: Secure registration and login system with password hashing
- **Personal Dashboard**: View recent appointments and active prescriptions
- **Appointment Management**: Book appointments with available doctors
- **Medical Records**: Access prescription history and appointment records
- **Profile Management**: Update personal and insurance information

### Admin Portal
- **Analytics Dashboard**: View patient demographics, registration trends, and system statistics
- **Patient Management**: Full CRUD operations for patient records with search and filtering
- **Appointment Oversight**: Manage all appointments with status updates
- **Prescription Management**: Process prescriptions and handle refill requests
- **Comprehensive Search**: Filter and search across all system data

### API Features
- RESTful API endpoints for all core functionality
- Advanced patient lookup capabilities
- Flexible date/time parsing supporting multiple formats
- Comprehensive error handling with detailed messages

## Tech Stack

- **Backend**: Flask (Python 3.x)
- **Database**: SQLite with SQLAlchemy ORM
- **Frontend**: HTML/CSS with Bootstrap 5.3.0
- **Authentication**: Werkzeug password hashing with Flask sessions
- **Additional Libraries**:
  - Flask-Migrate (database migrations)
  - Flask-Limiter (rate limiting)
  - Flask-CORS (cross-origin requests)

## Installation

### Prerequisites
- Python 3.7 or higher
- pip (Python package manager)
- Virtual environment (recommended)

### Setup Instructions

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd patientPortal
   ```

2. **Create and activate a virtual environment**
   ```bash
   python -m venv venv
   
   # On Windows
   venv\Scripts\activate
   
   # On Unix or MacOS
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Initialize the database**
   ```bash
   python init_db.py
   ```

5. **Run the application**
   ```bash
   python run.py
   ```

The application will be available at `http://localhost:5000`

## Demo Credentials

### Patient Account
- **Username**: john_doe
- **Password**: password123

### Admin Account
- **Username**: admin
- **Password**: admin123

## Project Structure

```
patientPortal/
├── app.py                  # Main application file with routes and models
├── run.py                  # Application entry point
├── init_db.py             # Database initialization with sample data
├── requirements.txt       # Python dependencies
├── instance/
│   └── patient_portal.db  # SQLite database file
├── templates/
│   ├── admin/            # Admin interface templates
│   │   ├── admin_dashboard.html
│   │   ├── admin_patients.html
│   │   ├── admin_appointments.html
│   │   └── admin_prescriptions.html
│   ├── login.html
│   ├── register.html
│   ├── dashboard.html
│   ├── appointments.html
│   ├── prescriptions.html
│   └── book_appointment.html
└── patient_portal.log     # Application log file
```

## Database Schema

### Models

- **Patient**: User accounts with personal, contact, and insurance information
- **Doctor**: Healthcare providers with specialties
- **Appointment**: Scheduled appointments linking patients and doctors
- **Prescription**: Medication prescriptions with dosage and refill information
- **Admin**: Administrative users for system management

## API Documentation

### Authentication Endpoints
- `POST /api/auth/login` - User login
- `POST /api/auth/logout` - User logout
- `POST /api/auth/register` - New patient registration

### Patient Endpoints
- `GET /api/patients` - List all patients
- `GET /api/patients/<id>` - Get patient details
- `GET /api/patients/lookup/<phone>` - Lookup patient by phone
- `PUT /api/patients/<id>` - Update patient information
- `DELETE /api/patients/<id>` - Delete patient record

### Appointment Endpoints
- `GET /api/appointments` - List all appointments
- `GET /api/appointments/<id>` - Get appointment details
- `POST /api/appointments` - Create new appointment
- `PUT /api/appointments/<id>` - Update appointment
- `DELETE /api/appointments/<id>` - Cancel appointment

### Doctor Endpoints
- `GET /api/doctors` - List all doctors
- `GET /api/doctors/<id>` - Get doctor details

## Security Features

- Password hashing using Werkzeug security
- Session-based authentication
- SQL injection protection via SQLAlchemy ORM
- Input validation and sanitization
- Masked SSN display for privacy
- Rate limiting capabilities
- CORS configuration for API access

## Development

### Running in Development Mode
```bash
export FLASK_ENV=development  # Unix/MacOS
set FLASK_ENV=development     # Windows
python run.py
```

### Database Migrations
The application supports database migrations using Flask-Migrate. To create and apply migrations:

```bash
flask db init      # Initialize migrations
flask db migrate   # Create migration
flask db upgrade   # Apply migration
```

### Logging
Application logs are stored in `patient_portal.log` with automatic rotation when the file reaches 10MB.

## Testing

The application includes sample data for testing various features:
- Multiple patient records with different demographics
- Sample appointments with various statuses
- Test prescriptions with different medications
- Demo doctors with various specialties

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For issues, questions, or suggestions, please open an issue in the repository.

## Acknowledgments

- Flask framework and its extensions
- Bootstrap for responsive UI components
- SQLAlchemy for database management
- The open-source community for various libraries used in this project