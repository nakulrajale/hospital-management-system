from django import forms
from django.contrib.auth.password_validation import validate_password
from django.db import transaction

from accounts.models import User

from .models import (Appointment, Department, Doctor, MedicalRecord, Nurse,
                     Patient, Prescription, Schedule)

DATE = forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")
TIME = forms.TimeInput(attrs={"type": "time", "step": 1800}, format="%H:%M")


class DepartmentForm(forms.ModelForm):
    class Meta:
        model = Department
        fields = ["name", "description"]


class ScheduleForm(forms.ModelForm):
    class Meta:
        model = Schedule
        fields = ["staff", "weekday", "start_time", "end_time"]
        widgets = {"start_time": TIME, "end_time": TIME}


class AppointmentForm(forms.ModelForm):
    """Patients book for themselves; administrators also pick the patient."""

    class Meta:
        model = Appointment
        fields = ["patient", "doctor", "date", "time", "reason"]
        widgets = {"date": DATE, "time": TIME}

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["doctor"].queryset = Doctor.objects.filter(user__is_active=True)
        self.fields["patient"].queryset = Patient.objects.filter(user__is_active=True)
        if user.role == User.Role.PATIENT:
            del self.fields["patient"]
            self.instance.patient = user.patient

    def _get_validation_exclusions(self):
        # "status" is not on the form, but the double-booking constraint needs it.
        return super()._get_validation_exclusions() - {"status"}


class StaffForm(forms.ModelForm):
    """Creates the login account and the doctor/nurse profile together."""

    role = forms.ChoiceField(choices=[
        (User.Role.DOCTOR, "Doctor"), (User.Role.NURSE, "Nurse"),
        (User.Role.PHARMACIST, "Pharmacist"),
    ])
    password = forms.CharField(widget=forms.PasswordInput)
    department = forms.ModelChoiceField(
        Department.objects.all(), required=False, help_text="Required for doctors and nurses."
    )
    specialization = forms.CharField(required=False, help_text="Required for doctors.")

    class Meta:
        model = User
        fields = ["username", "first_name", "last_name", "email", "phone"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:  # editing: role and password stay as they are
            del self.fields["password"]
            self.fields["role"].disabled = True
            self.initial["role"] = self.instance.role
            profile = getattr(self.instance, self.instance.role, None)
            if profile:
                self.initial["department"] = profile.department
                self.initial["specialization"] = getattr(profile, "specialization", "")

    def clean(self):
        data = super().clean()
        role = data.get("role")
        if role in ("doctor", "nurse") and not data.get("department"):
            self.add_error("department", "Select a department.")
        if role == "doctor" and not data.get("specialization"):
            self.add_error("specialization", "Enter a specialization.")
        if data.get("password"):
            try:
                validate_password(data["password"], self.instance)
            except forms.ValidationError as error:
                self.add_error("password", error)
        return data

    @transaction.atomic
    def save(self, commit=True):
        user = super().save(commit=False)
        data = self.cleaned_data
        if not user.pk:
            user.role = data["role"]
            user.set_password(data["password"])
        user.save()
        if user.role == User.Role.DOCTOR:
            Doctor.objects.update_or_create(user=user, defaults={
                "department": data["department"], "specialization": data["specialization"]})
        elif user.role == User.Role.NURSE:
            Nurse.objects.update_or_create(user=user, defaults={"department": data["department"]})
        return user


class PatientForm(forms.ModelForm):
    first_name = forms.CharField(max_length=150)
    last_name = forms.CharField(max_length=150)
    phone = forms.CharField(max_length=15, required=False)

    class Meta:
        model = Patient
        fields = ["date_of_birth", "gender", "blood_group", "address"]
        widgets = {"date_of_birth": DATE, "address": forms.Textarea(attrs={"rows": 3})}

    field_order = ["first_name", "last_name", "phone"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            for name in self.field_order:
                self.initial[name] = getattr(self.instance.user, name)

    @transaction.atomic
    def save(self, commit=True):
        patient = super().save(commit=False)
        for name in self.field_order:
            setattr(patient.user, name, self.cleaned_data[name])
        patient.user.save()
        patient.save()
        return patient


class MedicalRecordForm(forms.ModelForm):
    class Meta:
        model = MedicalRecord
        fields = ["diagnosis", "notes"]


class PrescriptionForm(forms.ModelForm):
    class Meta:
        model = Prescription
        fields = ["medicine", "dosage"]
