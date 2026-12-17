from django.contrib import admin

from . import models

for model in (
    models.Department, models.Doctor, models.Nurse, models.Patient,
    models.Schedule, models.Appointment, models.MedicalRecord, models.Prescription,
):
    admin.site.register(model)
