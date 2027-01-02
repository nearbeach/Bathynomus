"""Module providing the OpenAPI description of the api, and the Swagger page that shows it"""

from django.shortcuts import redirect
from django.urls import reverse
from django.utils.http import urlencode
from drf_spectacular.settings import patched_settings
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework.permissions import IsAuthenticated

from Bathynomus.utils.api.schema import SETTINGS
from Bathynomus.views.api_v1.base import BathynomusSessionAuthentication


class SchemaView(SpectacularAPIView):
    """
    The OpenAPI description, as YAML, or as JSON with ?format=json

    Only for people who are logged in, like the rest of the api.
    """

    authentication_classes = [BathynomusSessionAuthentication]
    permission_classes = [IsAuthenticated]
    custom_settings = SETTINGS


class DocsView(SpectacularSwaggerView):
    """The Swagger page. People who are not logged in go to the login page, and come back here afterwards"""

    authentication_classes = [BathynomusSessionAuthentication]
    permission_classes = []
    url_name = "api_schema"
    title = SETTINGS["TITLE"]

    def get(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect(f"{reverse('login')}?{urlencode({'next': request.get_full_path()})}")

        # The settings of the Swagger page, like where its files come from, are only read here
        with patched_settings(SETTINGS):
            return super().get(request, *args, **kwargs)
