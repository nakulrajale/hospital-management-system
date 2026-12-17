import datetime as dt

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from accounts.models import User
from hospital.models import Department, Doctor, Nurse, Patient, Schedule


class Command(BaseCommand):
    help = "Create demo accounts for local testing (password: Demo@12345)."

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("Demo accounts are only for local development (DEBUG=True).")

        dept, _ = Department.objects.get_or_create(name="General Medicine")
        people = [("admin1", "admin", "Asha"), ("doctor1", "doctor", "Ravi"),
                  ("nurse1", "nurse", "Meena"), ("pharma1", "pharmacist", "Imran"),
                  ("patient1", "patient", "Priya")]
        users = {}
        for username, role, name in people:
            user, created = User.objects.get_or_create(
                username=username, defaults={"role": role, "first_name": name})
            if created:
                user.set_password("Demo@12345")
                user.save()
            users[role] = user

        Doctor.objects.get_or_create(user=users["doctor"],
                                     defaults={"department": dept, "specialization": "Physician"})
        Nurse.objects.get_or_create(user=users["nurse"], defaults={"department": dept})
        Patient.objects.get_or_create(user=users["patient"],
                                      defaults={"date_of_birth": dt.date(2000, 1, 1), "gender": "F"})
        for day in range(6):  # Monday to Saturday
            Schedule.objects.get_or_create(staff=users["doctor"], weekday=day,
                                           start_time=dt.time(9), end_time=dt.time(17))
        self.stdout.write(self.style.SUCCESS("Demo data ready."))
