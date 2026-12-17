from django.urls import path

from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),

    path("departments/", views.department_list, name="departments"),
    path("departments/new/", views.department_edit, name="department_new"),
    path("departments/<int:pk>/edit/", views.department_edit, name="department_edit"),
    path("departments/<int:pk>/delete/", views.department_delete, name="department_delete"),

    path("staff/", views.staff_list, name="staff"),
    path("staff/new/", views.staff_edit, name="staff_new"),
    path("staff/<int:pk>/edit/", views.staff_edit, name="staff_edit"),
    path("users/<int:pk>/toggle/", views.user_toggle, name="user_toggle"),

    path("patients/", views.patient_list, name="patients"),
    path("patients/<int:pk>/", views.patient_detail, name="patient_detail"),
    path("patients/<int:pk>/edit/", views.patient_edit, name="patient_edit"),
    path("patients/<int:patient_pk>/records/new/", views.record_edit, name="record_new"),
    path("records/<int:pk>/edit/", views.record_edit, name="record_edit"),
    path("records/<int:record_pk>/prescribe/", views.prescribe, name="prescribe"),

    path("pharmacy/", views.pharmacy, name="pharmacy"),
    path("pharmacy/<int:pk>/dispense/", views.dispense, name="dispense"),

    path("schedules/", views.schedule_list, name="schedules"),
    path("schedules/new/", views.schedule_edit, name="schedule_new"),
    path("schedules/<int:pk>/edit/", views.schedule_edit, name="schedule_edit"),
    path("schedules/<int:pk>/delete/", views.schedule_delete, name="schedule_delete"),

    path("appointments/", views.appointment_list, name="appointments"),
    path("appointments/new/", views.appointment_edit, name="appointment_new"),
    path("appointments/<int:pk>/edit/", views.appointment_edit, name="appointment_edit"),
    path("appointments/<int:pk>/<str:status>/", views.appointment_status, name="appointment_status"),
]
