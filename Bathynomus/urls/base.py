"""URL patterns for Bathynomus - root level"""
from django.urls import path, include

from Bathynomus.views.application.application_views import ApplicationView

urlpatterns = [
    # Fallback urls to the frontend
    path("<path:_>", ApplicationView.as_view(), name="application"),
    path("", ApplicationView.as_view(), name="application"),
]


"""
NOTES
~~~~~

-- PRODUCT --
/api/v1/product
/api/v1/product/<product_id>
/api/v1/product/<product_id>/requirement
/api/v1/product/<product_id>/requirement/<requirement_id>

-- PRODUCT TEST RUN --
/api/v1/product/<product_id>/test_run
/api/v1/product/<product_id>/test_run/<test_run_id>
/api/v1/product/<product_id>/test_run/<test_run_id>/test_case_result
/api/v1/product/<product_id>/test_run/<test_run_id>/test_case_result/<test_case_result_id>


** Each folder and test case is owned by one product, which decides who has access to it. A test run can include
   test cases from any product the user can read, so we don't need to specify the product_id **
-- FOLDER --
/api/v1/folder
/api/v1/folder/<folder_id>

-- TEST CASE --
/api/v1/test_case
/api/v1/test_case/<test_case_id>


"""
