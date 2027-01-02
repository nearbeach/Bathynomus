"""URL patterns for version 1 of the Bathynomus api"""

from django.urls import include, path
from rest_framework.routers import SimpleRouter

from Bathynomus.views.api_v1.bug_api_view import BugViewSet
from Bathynomus.views.api_v1.folder_api_view import FolderViewSet
from Bathynomus.views.api_v1.product_api_view import ProductViewSet
from Bathynomus.views.api_v1.requirement_api_view import RequirementViewSet
from Bathynomus.views.api_v1.schema_api_view import DocsView, SchemaView
from Bathynomus.views.api_v1.session_api_view import PasswordView, SessionView
from Bathynomus.views.api_v1.test_case_api_view import TestCaseVersionViewSet, TestCaseViewSet
from Bathynomus.views.api_v1.test_run_api_view import TestCaseResultViewSet, TestRunViewSet

router = SimpleRouter()
router.register("folder", FolderViewSet, basename="folder")
router.register(
    r"product/(?P<product_id>[^/.]+)/test_run/(?P<test_run_id>[^/.]+)/test_case_result",
    TestCaseResultViewSet,
    basename="test_case_result",
)
router.register(r"product/(?P<product_id>[^/.]+)/bug", BugViewSet, basename="bug")
router.register(r"product/(?P<product_id>[^/.]+)/requirement", RequirementViewSet, basename="requirement")
router.register(r"product/(?P<product_id>[^/.]+)/test_run", TestRunViewSet, basename="test_run")
router.register("product", ProductViewSet, basename="product")
router.register(
    r"test_case/(?P<test_case_id>[^/.]+)/test_case_version",
    TestCaseVersionViewSet,
    basename="test_case_version",
)
router.register("test_case", TestCaseViewSet, basename="test_case")

urlpatterns = [
    path("docs/", DocsView.as_view(), name="api_docs"),
    path("schema/", SchemaView.as_view(), name="api_schema"),
    path("session/", SessionView.as_view(), name="session"),
    path("session/password/", PasswordView.as_view(), name="session_password"),
    path("", include(router.urls)),
]
