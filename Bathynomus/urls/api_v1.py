"""URL patterns for version 1 of the Bathynomus api"""

from django.urls import include, path
from rest_framework.routers import SimpleRouter

from Bathynomus.views.api_v1.folder_api_view import FolderViewSet
from Bathynomus.views.api_v1.product_api_view import ProductViewSet
from Bathynomus.views.api_v1.session_api_view import SessionView
from Bathynomus.views.api_v1.test_case_api_view import TestCaseVersionViewSet, TestCaseViewSet

router = SimpleRouter()
router.register("folder", FolderViewSet, basename="folder")
router.register("product", ProductViewSet, basename="product")
router.register(
    r"test_case/(?P<test_case_id>[^/.]+)/test_case_version",
    TestCaseVersionViewSet,
    basename="test_case_version",
)
router.register("test_case", TestCaseViewSet, basename="test_case")

urlpatterns = [
    path("session/", SessionView.as_view(), name="session"),
    path("", include(router.urls)),
]
