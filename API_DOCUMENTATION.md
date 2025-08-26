# Patient Portal API Documentation

This document provides details on how to use the Patient Portal API.

## Getting Started

1. Import the Postman collection by going to Postman and clicking: File > Import > Upload Files
   - Select the `patient_portal_api.postman_collection.json` file

2. Set up the environment variable:
   - In Postman, click the "Environments" tab
   - Create a new environment named "Patient Portal"
   - Add a variable named `base_url` with the value `http://localhost:5000` (or your server URL)
   - Click "Save" and select this environment from the dropdown in the top right

## Authentication

### Login

**Endpoint:** `POST /api/auth/login`

**Description:** Authenticate a user (patient or admin) and get a token

**Request Body:**
```json
{
    "username": "admin",
    "password": "admin123"
}
```

**Response:**
```json
{
    "token": "admin_demo_token",
    "user_id": 1,
    "username": "admin",
    "role": "admin",
    "name": "Admin User"
}
```

### Patient Lookup by Phone

**Endpoint:** `POST /api/patients/lookup`

**Description:** Look up a patient by phone number and return comprehensive information. This endpoint is particularly useful for integrating with phone systems, CRMs, or automated calling systems.

**Request Body:**
```json
{
    "phone_number": "555-123-4567"
}
```

**Response:**
```json
{
    "found": true,
    "patient": {
        "id": 1,
        "name": "John Doe",
        "date_of_birth": "1985-05-15",
        "age": 38,
        "phone": "555-123-4567",
        "email": "john.doe@example.com",
        "masked_ssn": "XXX-XX-6789",
        "address": {
            "street": "123 Main St",
            "city": "Anytown",
            "state": "CA",
            "zip": "90210"
        },
        "insurance": {
            "carrier": "Blue Cross",
            "id": "BC12345678"
        }
    },
    "appointments": {
        "count": 2,
        "recent": [
            {
                "id": 3,
                "doctor_name": "Dr. John Smith",
                "date": "2023-09-20",
                "time": "10:30",
                "status": "scheduled"
            },
            {
                "id": 2,
                "doctor_name": "Dr. Sarah Johnson",
                "date": "2023-08-15",
                "time": "14:00",
                "status": "completed"
            }
        ],
        "next_appointment": {
            "id": 3,
            "doctor_name": "Dr. John Smith",
            "date": "2023-09-20",
            "time": "10:30",
            "status": "scheduled"
        }
    },
    "prescriptions": {
        "count": 1,
        "recent": [
            {
                "id": 1,
                "medication": "Lisinopril",
                "prescribed_date": "2023-08-15",
                "status": "active"
            }
        ],
        "active": [
            {
                "id": 1,
                "medication": "Lisinopril",
                "prescribed_date": "2023-08-15",
                "status": "active"
            }
        ]
    }
}
```

**Not Found Response:**
```json
{
    "found": false,
    "message": "No patient found with the provided phone number"
}
```

**Features:**
- Supports multiple phone number formats (with or without dashes, parentheses, etc.)
- Returns masked SSN for security (only shows last 4 digits)
- Includes patient's age calculated from date of birth
- Provides recent and upcoming appointments
- Lists recent and active prescriptions
- Includes insurance and address information when available

## Patients

### Get All Patients

**Endpoint:** `GET /api/patients`

**Description:** Get a list of patients with pagination and optional search

**Query Parameters:**
- `limit`: Number of patients to return (default: 20)
- `offset`: Pagination offset (default: 0)
- `search`: Search term to filter patients (optional)

**Response:**
```json
{
    "total": 10,
    "offset": 0,
    "limit": 20,
    "patients": [
        {
            "id": 1,
            "username": "john_doe",
            "email": "john.doe@example.com",
            "first_name": "John",
            "last_name": "Doe",
            "date_of_birth": "1985-05-15",
            "phone": "555-123-4567",
            "created_at": "2023-09-01T10:00:00.000000"
        },
        // More patients...
    ]
}
```

### Get Patient by ID

**Endpoint:** `GET /api/patients/{patient_id}`

**Description:** Get detailed information about a specific patient

**Response:**
```json
{
    "id": 1,
    "username": "john_doe",
    "email": "john.doe@example.com",
    "first_name": "John",
    "last_name": "Doe",
    "date_of_birth": "1985-05-15",
    "age": 38,
    "phone": "555-123-4567",
    "insurance_carrier": "Blue Cross",
    "insurance_id": "BC12345678",
    "address": {
        "street": "123 Main St",
        "city": "Anytown",
        "state": "CA",
        "zip": "90210"
    },
    "created_at": "2023-09-01T10:00:00.000000",
    "appointment_count": 2,
    "prescription_count": 1
}
```

### Create Patient

**Endpoint:** `POST /api/patients`

**Description:** Create a new patient record

**Request Body:**
```json
{
    "username": "new_patient",
    "email": "patient@example.com",
    "password": "password123",
    "first_name": "New",
    "last_name": "Patient",
    "date_of_birth": "1990-01-01",
    "phone": "555-123-4567",
    "insurance_carrier": "Blue Cross",
    "insurance_id": "BC123456789",
    "address_street": "123 Main St",
    "address_city": "Anytown",
    "address_state": "CA",
    "address_zip": "90210"
}
```

**Date Format Support**:
The API now supports multiple date formats for the `date_of_birth` field:
- `YYYY-MM-DD` (e.g., "1990-01-01")
- `DD-MM-YYYY` (e.g., "01-01-1990")
- `MM-DD-YYYY` (e.g., "01-01-1990")
- `DD/MM/YYYY` (e.g., "01/01/1990")
- `MM/DD/YYYY` (e.g., "01/01/1990")
- `YYYY/MM/DD` (e.g., "1990/01/01")

**Important Request Guidelines**:
- Set the `Content-Type` header to `application/json`
- Ensure all required fields (username, email, password, first_name, last_name, date_of_birth) are provided
- Use a valid JSON request body (check for proper syntax, quotes, and braces)

**Sample cURL Request**:
```bash
curl -X POST http://localhost:5000/api/patients \
  -H "Content-Type: application/json" \
  -d '{
    "username": "new_patient",
    "email": "patient@example.com",
    "password": "password123",
    "first_name": "New",
    "last_name": "Patient",
    "date_of_birth": "16-07-1981",
    "phone": "555-123-4567",
    "insurance_carrier": "Blue Cross",
    "insurance_id": "BC123456789",
    "address_street": "123 Main St",
    "address_city": "Anytown",
    "address_state": "CA",
    "address_zip": "90210"
  }'
```

**Response:**
```json
{
    "id": 2,
    "username": "new_patient",
    "email": "patient@example.com",
    "first_name": "New",
    "last_name": "Patient",
    "created_at": "2023-09-10T15:30:00.000000"
}
```

### Update Patient

**Endpoint:** `PUT /api/patients/{patient_id}`

**Description:** Update an existing patient's information

**Request Body:**
```json
{
    "first_name": "Updated",
    "last_name": "Patient",
    "phone": "555-987-6543",
    "address": {
        "street": "456 Oak Ave",
        "city": "New City",
        "state": "NY",
        "zip": "10001"
    },
    "insurance_carrier": "Aetna",
    "insurance_id": "AE987654321"
}
```

**Response:**
```json
{
    "id": 1,
    "username": "john_doe",
    "email": "john.doe@example.com",
    "first_name": "Updated",
    "last_name": "Patient",
    "updated_at": "2023-09-15T12:00:00.000000"
}
```

### Delete Patient

**Endpoint:** `DELETE /api/patients/{patient_id}`

**Description:** Delete a patient and all associated records

**Response:**
```json
{
    "message": "Patient deleted successfully",
    "patient": {
        "id": 1,
        "username": "john_doe",
        "email": "john.doe@example.com"
    }
}
```

## Appointments

### Get All Appointments

**Endpoint:** `GET /api/appointments`

**Description:** Get a list of appointments with pagination and optional filters

**Query Parameters:**
- `limit`: Number of appointments to return (default: 20)
- `offset`: Pagination offset (default: 0)
- `patient_id`: Filter by patient ID (optional)
- `status`: Filter by status (scheduled, completed, cancelled) (optional)

**Response:**
```json
{
    "total": 5,
    "offset": 0,
    "limit": 20,
    "appointments": [
        {
            "id": 1,
            "patient_id": 1,
            "patient_name": "John Doe",
            "doctor_id": 1,
            "doctor_name": "Dr. John Smith",
            "doctor_specialty": "Cardiology",
            "appointment_date": "2023-09-20T10:30:00.000000",
            "status": "scheduled",
            "notes": null,
            "created_at": "2023-09-01T11:00:00.000000"
        },
        // More appointments...
    ]
}
```

### Get Appointment by ID

**Endpoint:** `GET /api/appointments/{appointment_id}`

**Description:** Get detailed information about a specific appointment

**Response:**
```json
{
    "id": 1,
    "patient": {
        "id": 1,
        "name": "John Doe",
        "email": "john.doe@example.com"
    },
    "doctor": {
        "id": 1,
        "name": "Dr. John Smith",
        "specialty": "Cardiology"
    },
    "appointment_date": "2023-09-20T10:30:00.000000",
    "status": "scheduled",
    "notes": null,
    "created_at": "2023-09-01T11:00:00.000000"
}
```

### Update Appointment

**Endpoint:** `PUT /api/appointments/{appointment_id}`

**Description:** Update an existing appointment's details including doctor, date/time, status, or notes

**Request Body:**
```json
{
    "doctor_id": 2,
    "requested_date": "2023-11-10",
    "requested_time": "11:15 AM",
    "status": "scheduled",
    "notes": "Rescheduled from previous appointment"
}
```

**Alternatively, you can provide an ISO-formatted date:**
```json
{
    "appointment_date": "2023-11-10T11:15:00",
    "status": "scheduled"
}
```

**Date/Time Format Support**:

The API supports the same flexible date and time formats as the create appointment endpoint:
- Date formats: YYYY-MM-DD, DD-MM-YYYY, MM-DD-YYYY, DD/MM/YYYY, MM/DD/YYYY, YYYY/MM/DD
- Time formats: HH:MM, HH:MM:SS, H:MM AM/PM, H:MM:SS AM/PM, HH.MM, H.MM AM/PM

**Response:**
```json
{
    "id": 1,
    "patient": {
        "id": 1,
        "name": "John Doe"
    },
    "doctor": {
        "id": 2,
        "name": "Dr. Sarah Johnson",
        "specialty": "Pediatrics"
    },
    "appointment_date": "2023-11-10T11:15:00.000000",
    "status": "scheduled",
    "notes": "Rescheduled from previous appointment",
    "message": "Appointment updated successfully"
}
```

### Cancel Appointment

**Endpoint:** `POST /api/appointments/{appointment_id}/cancel`

**Description:** Cancel an existing appointment

**Request Body (optional):**
```json
{
    "reason": "Patient requested cancellation due to schedule conflict"
}
```

**Response:**
```json
{
    "id": 1,
    "patient": {
        "id": 1,
        "name": "John Doe"
    },
    "appointment_date": "2023-09-20T10:30:00.000000",
    "status": "cancelled",
    "message": "Appointment cancelled successfully"
}
```

**Important Notes:**
- You cannot cancel an appointment that has already occurred (in the past)
- If a cancellation reason is provided, it will be added to the appointment notes
- The cancellation endpoint is a dedicated endpoint for this common operation, making it easier to implement cancellation features in the UI

### Create Appointment

**Endpoint:** `POST /api/appointments`

**Description:** Create a new appointment by specifying the patient ID, requested specialty, and preferred date/time

**Request Body:**
```json
{
    "patient_id": 1,
    "requested_specialty": "Cardiology",
    "requested_date": "2023-10-15",
    "requested_time": "10:30",
    "notes": "Annual checkup"
}
```

**Date/Time Format Support**:

The API now supports multiple date and time formats:

Supported date formats for `requested_date`:
- `YYYY-MM-DD` (e.g., "2023-10-15")
- `DD-MM-YYYY` (e.g., "15-10-2023")
- `MM-DD-YYYY` (e.g., "10-15-2023")
- `DD/MM/YYYY` (e.g., "15/10/2023")
- `MM/DD/YYYY` (e.g., "10/15/2023")
- `YYYY/MM/DD` (e.g., "2023/10/15")

Supported time formats for `requested_time`:
- `HH:MM` (e.g., "14:30")
- `HH:MM:SS` (e.g., "14:30:00")
- `H:MM AM/PM` (e.g., "2:30 PM")
- `H:MM:SS AM/PM` (e.g., "2:30:00 PM")
- `HH.MM` (e.g., "14.30")
- `H.MM AM/PM` (e.g., "2.30 PM")

**Response:**
```json
{
    "id": 2,
    "patient": {
        "id": 1,
        "name": "John Doe"
    },
    "doctor": {
        "id": 1,
        "name": "Dr. John Smith",
        "specialty": "Cardiology"
    },
    "appointment_date": "2023-10-15T10:30:00.000000",
    "status": "scheduled",
    "notes": "Annual checkup",
    "message": "Appointment scheduled with Dr. John Smith",
    "created_at": "2023-09-10T15:30:00.000000"
}
```

**Special Features:**
- Flexible date and time format support for easier appointment scheduling
- If no doctor with the exact requested specialty is found, the system will assign the closest match
- Validations ensure appointments are only scheduled during business hours (9 AM to 5 PM)
- Weekend appointments are not available
- Detects and prevents double-booking of doctors
- Returns helpful error messages and suggestions if the appointment cannot be scheduled

## Doctors

### Get All Doctors

**Endpoint:** `GET /api/doctors`

**Description:** Get a list of all doctors

**Response:**
```json
{
    "total": 5,
    "doctors": [
        {
            "id": 1,
            "name": "Dr. John Smith",
            "specialty": "Cardiology",
            "appointment_count": 3
        },
        {
            "id": 2,
            "name": "Dr. Sarah Johnson",
            "specialty": "Pediatrics",
            "appointment_count": 2
        },
        // More doctors...
    ]
}
```

## Testing the API

1. Start the Patient Portal application:
   ```
   python run.py
   ```

2. Make sure you have created the database and added sample data:
   ```
   python init_db.py
   ```

3. Open Postman and use the imported collection to make API requests.

4. For endpoints that require authentication, first use the "Login" endpoint to get a token.
   - In a real application, you would add this token to the Authorization header for subsequent requests.

## Notes

- This is a demo API with simplified authentication.
- The `token` returned by the login endpoint is a placeholder.
- In a production environment, you would use JWT or similar token-based authentication.