from django.contrib.auth import login
from django.shortcuts import redirect, render

from .forms import PatientRegistrationForm


def register(request):
    """Public sign-up. Only patient accounts can be created here."""
    form = PatientRegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        login(request, form.save())
        return redirect("dashboard")
    return render(request, "registration/register.html", {"form": form})
