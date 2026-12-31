"""URL patterns for version 1 of the Bathynomus api"""

from django.urls import include, path
from rest_framework.routers import SimpleRouter

from Bathynomus.views.api_v1.product_api_view import ProductViewSet
from Bathynomus.views.api_v1.session_api_view import SessionView

router = SimpleRouter()
router.register("product", ProductViewSet, basename="product")

urlpatterns = [
    path("session/", SessionView.as_view(), name="session"),
    path("", include(router.urls)),
]
