"""Module providing the Application views for Bathynomus"""

from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import ensure_csrf_cookie


# The frontend reads the csrf token from the cookie
@method_decorator(ensure_csrf_cookie, name="dispatch")
class ApplicationView(LoginRequiredMixin, View):
    """Class serving the frontend, which does its own routing"""

    login_url = reverse_lazy("login")

    @staticmethod
    def get(request, _=None):
        return render(request, "Bathynomus/application.html")


@method_decorator(ensure_csrf_cookie, name="dispatch")
class LoginView(View):
    """Class serving the login page"""

    @staticmethod
    def get(request):
        if request.user.is_authenticated:
            return redirect("home")

        return render(request, "Bathynomus/login.html")
