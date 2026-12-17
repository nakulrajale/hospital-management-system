import datetime as dt
from io import StringIO

from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.models import User

from .models import Appointment, Department, Doctor, MedicalRecord, Patient, Prescription


@override_settings(DEBUG=True)
class HMSTests(TestCase):
    def setUp(self):
        call_command("seed_demo", stdout=StringIO())
        day = timezone.localdate() + dt.timedelta(days=1)
        if day.weekday() == 6:
            day += dt.timedelta(days=1)
        self.slot = {"doctor": Doctor.objects.get().pk, "date": day, "time": "10:00", "reason": "Fever"}

    def login(self, username):
        self.client.login(username=username, password="Demo@12345")

    def book(self, **changes):
        return self.client.post(reverse("appointment_new"), {**self.slot, **changes})

    def test_every_page_loads_for_each_role(self):
        pages = {
            "admin1": ["dashboard", "appointments", "appointment_new", "patients", "staff", "staff_new",
                       "departments", "department_new", "schedules", "schedule_new", "pharmacy"],
            "doctor1": ["dashboard", "appointments", "patients", "schedules"],
            "nurse1": ["dashboard", "appointments", "patients", "schedules"],
            "pharma1": ["dashboard", "pharmacy", "schedules"],
            "patient1": ["dashboard", "appointments", "appointment_new", "schedules"],
        }
        for username, names in pages.items():
            self.login(username)
            for name in names:
                with self.subTest(user=username, page=name):
                    self.assertEqual(self.client.get(reverse(name)).status_code, 200)

    def test_booking_and_double_booking(self):
        self.login("patient1")
        self.assertEqual(self.book().status_code, 302)
        self.assertContains(self.book(), "already booked")
        self.assertEqual(Appointment.objects.count(), 1)

    def test_booking_outside_shift_or_in_past_is_rejected(self):
        self.login("patient1")
        self.assertContains(self.book(time="20:00"), "not on duty")
        self.assertContains(self.book(date=timezone.localdate() - dt.timedelta(days=2)), "in the future")
        self.assertEqual(Appointment.objects.count(), 0)

    def test_cancelled_slot_can_be_rebooked(self):
        self.login("patient1")
        self.book()
        pk = Appointment.objects.get().pk
        self.client.post(reverse("appointment_status", args=[pk, "cancelled"]))
        self.assertEqual(self.book().status_code, 302)

    def test_roles_are_enforced(self):
        self.login("patient1")
        self.assertEqual(self.client.get(reverse("staff")).status_code, 403)
        other = Patient.objects.create(
            user=User.objects.create_user("p2", password="Demo@12345"),
            date_of_birth=dt.date(1990, 1, 1), gender="M")
        self.assertEqual(self.client.get(reverse("patient_detail", args=[other.pk])).status_code, 404)

    def test_admin_crud_for_staff_and_departments(self):
        self.login("admin1")
        self.client.post(reverse("department_new"), {"name": "Cardiology"})
        dept = Department.objects.get(name="Cardiology")
        data = {"username": "doc2", "first_name": "Neha", "last_name": "K", "role": "doctor",
                "password": "Str0ng!pass99", "department": dept.pk, "specialization": "Heart"}
        self.assertEqual(self.client.post(reverse("staff_new"), data).status_code, 302)
        user = User.objects.get(username="doc2")
        self.client.post(reverse("staff_edit", args=[user.pk]), {**data, "specialization": "ECG"})
        self.assertEqual(Doctor.objects.get(user=user).specialization, "ECG")
        self.client.post(reverse("department_delete", args=[dept.pk]))
        self.assertTrue(Department.objects.filter(pk=dept.pk).exists())  # protected

    def test_record_prescription_and_dispense(self):
        self.login("patient1")
        self.book()
        patient = Patient.objects.get()
        self.login("doctor1")
        self.client.post(reverse("record_new", args=[patient.pk]), {"diagnosis": "Viral fever"})
        record = MedicalRecord.objects.get()
        self.client.post(reverse("prescribe", args=[record.pk]), {"medicine": "Demo med", "dosage": "As advised"})
        self.assertContains(self.client.get(reverse("patient_detail", args=[patient.pk])), "Pending")
        self.login("pharma1")
        self.client.post(reverse("dispense", args=[Prescription.objects.get().pk]))
        self.assertIsNotNone(Prescription.objects.get().dispensed_at)

    def test_patient_registration_and_edit(self):
        response = self.client.post(reverse("register"), {
            "username": "newp", "first_name": "A", "last_name": "B", "email": "a@example.com",
            "phone": "999", "date_of_birth": "2001-05-05", "gender": "M",
            "password1": "Str0ng!pass99", "password2": "Str0ng!pass99"})
        self.assertEqual(response.status_code, 302)
        patient = Patient.objects.get(user__username="newp")
        self.client.post(reverse("patient_edit", args=[patient.pk]), {
            "first_name": "Z", "last_name": "B", "date_of_birth": "2001-05-05", "gender": "M"})
        patient.user.refresh_from_db()
        self.assertEqual(patient.user.first_name, "Z")
