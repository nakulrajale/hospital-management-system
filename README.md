# Hospital Management System

A Django web application for managing patients, appointments, staff and hospital operations.

## Features
- Login with role-based dashboards: administrator, doctor, nurse, pharmacist, patient
- Patient self-registration and searchable patient records
- Appointment booking, rescheduling and cancellation, with double-booking prevention
- Weekly doctor and nurse shift management
- Departments and staff management
- Medical records, prescriptions and pharmacy dispensing

## Tech stack
Python, Django 5.2 LTS, SQLite, HTML5, CSS3, JavaScript

## Run locally
```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo        # local demo accounts
python manage.py runserver
```
Open http://127.0.0.1:8000. Demo users: `admin1`, `doctor1`, `nurse1`, `pharma1`, `patient1`
(password `Demo@12345`, local development only).

## Tests
```bash
python manage.py test
```
