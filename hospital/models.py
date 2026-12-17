from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class Department(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Doctor(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    department = models.ForeignKey(Department, on_delete=models.PROTECT)
    specialization = models.CharField(max_length=100)

    class Meta:
        ordering = ["user__first_name"]

    def __str__(self):
        return f"Dr. {self.user} ({self.department})"


class Nurse(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    department = models.ForeignKey(Department, on_delete=models.PROTECT)

    def __str__(self):
        return str(self.user)


class Patient(models.Model):
    class Gender(models.TextChoices):
        FEMALE = "F", "Female"
        MALE = "M", "Male"
        OTHER = "O", "Other"

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    date_of_birth = models.DateField()
    gender = models.CharField(max_length=1, choices=Gender.choices)
    blood_group = models.CharField(max_length=3, blank=True)
    address = models.TextField(blank=True)

    class Meta:
        ordering = ["user__first_name"]

    def __str__(self):
        return str(self.user)


class Schedule(models.Model):
    """Weekly working hours of a doctor or nurse."""

    class Weekday(models.IntegerChoices):
        MONDAY = 0, "Monday"
        TUESDAY = 1, "Tuesday"
        WEDNESDAY = 2, "Wednesday"
        THURSDAY = 3, "Thursday"
        FRIDAY = 4, "Friday"
        SATURDAY = 5, "Saturday"
        SUNDAY = 6, "Sunday"

    staff = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        limit_choices_to={"role__in": ["doctor", "nurse"], "is_active": True},
    )
    weekday = models.IntegerField(choices=Weekday.choices)
    start_time = models.TimeField()
    end_time = models.TimeField()

    class Meta:
        ordering = ["weekday", "start_time"]

    def __str__(self):
        return f"{self.staff}: {self.get_weekday_display()} {self.start_time}-{self.end_time}"

    def clean(self):
        if not (self.start_time and self.end_time) or self.weekday is None or not self.staff_id:
            return
        if self.start_time >= self.end_time:
            raise ValidationError("End time must be after start time.")
        overlap = Schedule.objects.filter(
            staff_id=self.staff_id,
            weekday=self.weekday,
            start_time__lt=self.end_time,
            end_time__gt=self.start_time,
        ).exclude(pk=self.pk)
        if overlap.exists():
            raise ValidationError("This overlaps another shift for the same person.")


class Appointment(models.Model):
    class Status(models.TextChoices):
        BOOKED = "booked", "Booked"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    patient = models.ForeignKey(Patient, on_delete=models.PROTECT)
    doctor = models.ForeignKey(Doctor, on_delete=models.PROTECT)
    date = models.DateField()
    time = models.TimeField()
    reason = models.CharField(max_length=255)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.BOOKED)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date", "-time"]
        constraints = [
            # The database itself blocks double booking.
            models.UniqueConstraint(
                fields=["doctor", "date", "time"],
                condition=~models.Q(status="cancelled"),
                name="unique_active_slot",
                violation_error_message="This doctor is already booked at that time.",
            )
        ]

    def __str__(self):
        return f"{self.patient} with {self.doctor} on {self.date} {self.time}"

    def clean(self):
        if self.status != self.Status.BOOKED or not (self.date and self.time and self.doctor_id):
            return
        now = timezone.localtime()
        if (self.date, self.time) <= (now.date(), now.time()):
            raise ValidationError("Choose a date and time in the future.")
        if not self.doctor.user.is_active:
            raise ValidationError("This doctor is not available.")
        on_duty = Schedule.objects.filter(
            staff=self.doctor.user,
            weekday=self.date.weekday(),
            start_time__lte=self.time,
            end_time__gt=self.time,
        )
        if not on_duty.exists():
            raise ValidationError("The doctor is not on duty then. Check the schedule page.")
        if self.time.minute % 30 or self.time.second:
            raise ValidationError("Appointments start on the hour or half hour.")


class MedicalRecord(models.Model):
    patient = models.ForeignKey(Patient, on_delete=models.PROTECT, related_name="records")
    doctor = models.ForeignKey(Doctor, on_delete=models.PROTECT)
    diagnosis = models.CharField(max_length=255)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.patient}: {self.diagnosis}"


class Prescription(models.Model):
    record = models.ForeignKey(MedicalRecord, on_delete=models.CASCADE, related_name="prescriptions")
    medicine = models.CharField(max_length=100)
    dosage = models.CharField(max_length=100)
    dispensed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT
    )
    dispensed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.medicine} ({self.dosage})"
