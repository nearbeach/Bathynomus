"""Module providing the api for logging in and out, and for who is logged in"""

from django.contrib.auth import authenticate, login, logout
from django.urls import NoReverseMatch, reverse
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from Bathynomus.serializers.session_serializer import LoginSerializer
from Bathynomus.services.ProductService import ProductService
from Bathynomus.utils.api.login_throttle import LoginThrottle
from Bathynomus.views.api_v1.base import ApiMixin


def _get_admin_url(user) -> str | None:
    """Get the url of the admin pages, if the user can use them and the site has them"""
    if not user.is_staff:
        return None

    try:
        return reverse("admin:index")
    except NoReverseMatch:
        return None


# Django REST framework only checks the csrf token of users who are already logged in, and a login needs it as well
@method_decorator(csrf_protect, name="dispatch")
class SessionView(ApiMixin, APIView):
    """Class handling the session of the user"""

    throttle_classes = [LoginThrottle]

    def get_permissions(self):
        return [AllowAny() if self.request.method == "POST" else IsAuthenticated()]

    def get(self, request):
        """Who is logged in, and what they can do outside of a single product"""
        groups = ProductService(request.user).get_creation_groups()

        return Response({
            "username": request.user.get_username(),
            "name": request.user.get_full_name() or request.user.get_username(),
            "admin_url": _get_admin_url(request.user),
            "product_creation_groups": list(groups.values("id", "name")),
        })

    def post(self, request):
        """Log in"""
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = authenticate(request, **serializer.validated_data)
        if user is None:
            return Response(
                {"detail": "Incorrect username or password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        login(request, user)
        return Response(status=status.HTTP_204_NO_CONTENT)

    def delete(self, request):
        """Log out"""
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)
