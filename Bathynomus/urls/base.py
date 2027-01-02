"""URL patterns for Bathynomus - root level"""
from django.urls import include, path

from Bathynomus.views.api_v1.not_found_api_view import not_found
from Bathynomus.views.application.application_views import ApplicationView, LoginView

urlpatterns = [
    # API
    path("api/v1/", include("Bathynomus.urls.api_v1")),
    path("api/<path:_>", not_found),

    # Authentication
    path("login/", LoginView.as_view(), name="login"),

    # Fallback urls to the frontend
    path("<path:_>", ApplicationView.as_view(), name="application"),
    path("", ApplicationView.as_view(), name="home"),
]


"""
NOTES
~~~~~

-- DOCUMENTATION --
/api/v1/docs  (the Swagger page, for people who are logged in)
/api/v1/schema  (the OpenAPI description as YAML, or as JSON with ?format=json)

-- SESSION --
/api/v1/session  (GET who is logged in, POST log in, DELETE log out)
/api/v1/session/password  (POST change your own password)

-- PRODUCT --
/api/v1/product
/api/v1/product/<product_id>
/api/v1/product/<product_id>/bug
/api/v1/product/<product_id>/bug/<bug_id>  (PATCH with test_case_results sets the results it was found in)
/api/v1/product/<product_id>/requirement
/api/v1/product/<product_id>/requirement/<requirement_id>  (PATCH with test_cases sets the coverage)

-- PRODUCT TEST RUN --
/api/v1/product/<product_id>/test_run
/api/v1/product/<product_id>/test_run/<test_run_id>
/api/v1/product/<product_id>/test_run/<test_run_id>/csv
/api/v1/product/<product_id>/test_run/<test_run_id>/test_case_result/<test_case_result_id>  (GET includes its bugs)


** Each folder and test case is owned by one product, which decides who has access to it. A test run can include
   test cases from any product the user can read, so we don't need to specify the product_id **
-- FOLDER --
/api/v1/folder?product=<product_id>
/api/v1/folder/<folder_id>

-- TEST CASE --
/api/v1/test_case?product=<product_id>
/api/v1/test_case/<test_case_id>
/api/v1/test_case/<test_case_id>/test_case_version
/api/v1/test_case/<test_case_id>/test_case_version/<test_case_version_id>


"""
