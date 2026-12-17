from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.decorators import role_required
from accounts.models import User

from . import forms
from .models import (Appointment, Department, Doctor, MedicalRecord, Patient,
                     Prescription, Schedule)


def visible_appointments(user):
    """Which appointments each role may see."""
    queryset = Appointment.objects.select_related("patient__user", "doctor__user", "doctor__department")
    if user.role in ("admin", "nurse"):
        return queryset
    if user.role == "doctor":
        return queryset.filter(doctor__user=user)
    if user.role == "patient":
        return queryset.filter(patient__user=user)
    return queryset.none()


def save_form(request, form, title, success_url):
    """Shared create/update logic for simple forms."""
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                form.save()
        except IntegrityError:
            form.add_error(None, "That clashes with an existing entry. Please try again.")
        else:
            messages.success(request, "Saved.")
            return redirect(success_url)
    return render(request, "hospital/form.html", {"form": form, "title": title})


# ---------- Dashboards ----------

@login_required
def dashboard(request):
    user = request.user
    today = timezone.localdate()
    upcoming = visible_appointments(user).filter(date__gte=today, status="booked").order_by("date", "time")
    context = {"upcoming": upcoming[:10], "stats": []}
    if user.role == "admin":
        context["stats"] = [
            ("Patients", Patient.objects.filter(user__is_active=True).count()),
            ("Doctors", Doctor.objects.filter(user__is_active=True).count()),
            ("Departments", Department.objects.count()),
            ("Appointments today", Appointment.objects.filter(date=today).exclude(status="cancelled").count()),
        ]
    elif user.role in ("doctor", "nurse"):
        context["stats"] = [("Today's appointments", upcoming.filter(date=today).count())]
        context["shifts"] = Schedule.objects.filter(staff=user)
    elif user.role == "pharmacist":
        context["stats"] = [("Pending prescriptions", Prescription.objects.filter(dispensed_at=None).count())]
    else:
        context["stats"] = [("Upcoming appointments", upcoming.count())]
    return render(request, "hospital/dashboard.html", context)


# ---------- Departments ----------

@role_required("admin")
def department_list(request):
    return render(request, "hospital/departments.html", {"departments": Department.objects.all()})


@role_required("admin")
def department_edit(request, pk=None):
    instance = get_object_or_404(Department, pk=pk) if pk else None
    form = forms.DepartmentForm(request.POST or None, instance=instance)
    return save_form(request, form, "Department", "departments")


@role_required("admin")
@require_POST
def department_delete(request, pk):
    try:
        get_object_or_404(Department, pk=pk).delete()
        messages.success(request, "Department deleted.")
    except ProtectedError:
        messages.error(request, "This department still has staff, so it cannot be deleted.")
    return redirect("departments")


# ---------- Staff ----------

STAFF_ROLES = ["doctor", "nurse", "pharmacist"]


@role_required("admin")
def staff_list(request):
    staff = User.objects.filter(role__in=STAFF_ROLES).order_by("role", "first_name")
    return render(request, "hospital/staff.html", {"staff": staff})


@role_required("admin")
def staff_edit(request, pk=None):
    instance = get_object_or_404(User, pk=pk, role__in=STAFF_ROLES) if pk else None
    form = forms.StaffForm(request.POST or None, instance=instance)
    return save_form(request, form, "Staff member", "staff")


@role_required("admin")
@require_POST
def user_toggle(request, pk):
    """Deactivate instead of delete, so medical history is kept."""
    user = get_object_or_404(User, pk=pk, role__in=STAFF_ROLES + ["patient"])
    user.is_active = not user.is_active
    user.save(update_fields=["is_active"])
    messages.success(request, f"{user} is now {'active' if user.is_active else 'inactive'}.")
    return redirect("patients" if user.role == "patient" else "staff")


# ---------- Patients and medical records ----------

def visible_patients(user):
    queryset = Patient.objects.select_related("user")
    if user.role == "doctor":
        return queryset.filter(
            Q(appointment__doctor__user=user, appointment__status__in=["booked", "completed"])
            | Q(records__doctor__user=user)
        ).distinct()
    if user.role == "patient":
        return queryset.filter(user=user)
    return queryset


@role_required("admin", "doctor", "nurse")
def patient_list(request):
    query = request.GET.get("q", "").strip()
    patients = visible_patients(request.user)
    if query:
        patients = patients.filter(
            Q(user__first_name__icontains=query) | Q(user__last_name__icontains=query)
            | Q(user__phone__icontains=query))
    return render(request, "hospital/patients.html", {"patients": patients, "query": query})


@role_required("admin", "doctor", "nurse", "patient")
def patient_detail(request, pk):
    patient = get_object_or_404(visible_patients(request.user), pk=pk)
    records = patient.records.select_related("doctor__user").prefetch_related("prescriptions")
    return render(request, "hospital/patient_detail.html", {"patient": patient, "records": records})


@role_required("admin", "nurse", "patient")
def patient_edit(request, pk):
    patient = get_object_or_404(visible_patients(request.user), pk=pk)
    form = forms.PatientForm(request.POST or None, instance=patient)
    return save_form(request, form, "Patient details", patient_detail_url(patient))


def patient_detail_url(patient):
    return reverse("patient_detail", args=[patient.pk])


@role_required("doctor")
def record_edit(request, patient_pk=None, pk=None):
    if pk:  # only the author can edit a record
        record = get_object_or_404(MedicalRecord, pk=pk, doctor__user=request.user)
    else:
        patient = get_object_or_404(visible_patients(request.user), pk=patient_pk)
        record = MedicalRecord(patient=patient, doctor=request.user.doctor)
    form = forms.MedicalRecordForm(request.POST or None, instance=record)
    return save_form(request, form, f"Medical record for {record.patient}",
                     patient_detail_url(record.patient))


@role_required("doctor")
def prescribe(request, record_pk):
    record = get_object_or_404(MedicalRecord, pk=record_pk, doctor__user=request.user)
    form = forms.PrescriptionForm(request.POST or None, instance=Prescription(record=record))
    return save_form(request, form, f"Prescription for {record.patient}",
                     patient_detail_url(record.patient))


# ---------- Pharmacy ----------

@role_required("pharmacist", "admin")
def pharmacy(request):
    prescriptions = Prescription.objects.select_related(
        "record__patient__user", "record__doctor__user"
    ).order_by("dispensed_at", "record__created_at")
    return render(request, "hospital/pharmacy.html", {"prescriptions": prescriptions})


@role_required("pharmacist")
@require_POST
def dispense(request, pk):
    # The filter makes sure a prescription is dispensed only once.
    updated = Prescription.objects.filter(pk=pk, dispensed_at=None).update(
        dispensed_at=timezone.now(), dispensed_by=request.user)
    if updated:
        messages.success(request, "Marked as dispensed.")
    else:
        messages.error(request, "Already dispensed or not found.")
    return redirect("pharmacy")


# ---------- Schedules ----------

@login_required
def schedule_list(request):
    schedules = Schedule.objects.select_related("staff").filter(staff__is_active=True)
    if request.user.role == "patient":
        schedules = schedules.filter(staff__role="doctor")
    return render(request, "hospital/schedules.html", {"schedules": schedules})


@role_required("admin")
def schedule_edit(request, pk=None):
    instance = get_object_or_404(Schedule, pk=pk) if pk else None
    form = forms.ScheduleForm(request.POST or None, instance=instance)
    return save_form(request, form, "Shift", "schedules")


@role_required("admin")
@require_POST
def schedule_delete(request, pk):
    get_object_or_404(Schedule, pk=pk).delete()
    messages.success(request, "Shift deleted. Check any appointments already booked in it.")
    return redirect("schedules")


# ---------- Appointments ----------

@role_required("admin", "doctor", "nurse", "patient")
def appointment_list(request):
    return render(request, "hospital/appointments.html",
                  {"appointments": visible_appointments(request.user)})


@role_required("admin", "patient")
def appointment_edit(request, pk=None):
    """Book a new appointment, or reschedule an existing booked one."""
    instance = None
    if pk:
        instance = get_object_or_404(visible_appointments(request.user), pk=pk, status="booked")
    form = forms.AppointmentForm(request.POST or None, instance=instance, user=request.user)
    return save_form(request, form, "Reschedule appointment" if pk else "Book appointment",
                     "appointments")


@login_required
@require_POST
def appointment_status(request, pk, status):
    allowed = {"cancelled": ("admin", "patient", "doctor"), "completed": ("doctor",)}
    if request.user.role not in allowed.get(status, ()):
        raise PermissionDenied
    appointment = get_object_or_404(visible_appointments(request.user), pk=pk, status="booked")
    if status == "completed" and appointment.date > timezone.localdate():
        messages.error(request, "A future appointment cannot be completed.")
    else:
        appointment.status = status
        appointment.save(update_fields=["status"])
        messages.success(request, f"Appointment {status}.")
    return redirect("appointments")
