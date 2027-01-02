"""Module providing the api for test runs and their results"""

from django.http import HttpResponse
from django.utils.http import content_disposition_header
from drf_spectacular.utils import OpenApiParameter, OpenApiTypes, extend_schema_view
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from Bathynomus.decorators.check_user_permissions.object_permission import object_permission
from Bathynomus.serializers.schema_serializer import (
    ResultDetailSerializer,
    TestRunDetailSerializer,
    TestRunPageSerializer,
)
from Bathynomus.serializers.test_run_serializer import NewTestRunSerializer, TestCaseResultSerializer, TestRunSerializer
from Bathynomus.services.BugService import BugService
from Bathynomus.services.ReportService import ReportService
from Bathynomus.services.TestRunService import TestRunService
from Bathynomus.utils.api.get_user_level import has_additive_permission
from Bathynomus.utils.api.schema import describe
from Bathynomus.utils.enums.permission_enum import PermissionLevel
from Bathynomus.views.api_v1.base import ApiMixin


@extend_schema_view(
    list=describe(
        summary="List the test runs of a product", description="Newest first.", responses=TestRunPageSerializer,
    ),
    create=describe(
        summary="Create a test run",
        description="test_cases can come from any product where you can read the test cases. The test run keeps the "
                    "version each one has now.",
        request=NewTestRunSerializer,
        responses={201: TestRunDetailSerializer},
    ),
    retrieve=describe(summary="Get a test run, with its results", responses=TestRunDetailSerializer),
    partial_update=describe(
        summary="Change the title or description of a test run",
        request=TestRunSerializer,
        responses=TestRunDetailSerializer,
    ),
    destroy=describe(summary="Delete a test run", responses={204: None}),
    csv=describe(
        summary="Download the results as CSV",
        description="One line for each test case, for a spreadsheet. The times are in UTC.",
        responses={(200, "text/csv"): OpenApiTypes.STR},
    ),
)
class TestRunViewSet(ApiMixin, viewsets.GenericViewSet):
    """Class handling crud for the test runs of a product"""

    @object_permission(PermissionLevel.READ_ONLY)
    def list(self, request, product_id, user_level):
        service = TestRunService(request.user)
        page = self.paginate_queryset(service.get_list(product_id))
        response = self.get_paginated_response(service.serialize_list(page))
        response.data.update({"product": service.get_product(product_id), "user_level": user_level})
        return response

    @object_permission(PermissionLevel.ADD_AND_EDIT)
    def create(self, request, product_id, user_level):
        data = TestRunService(request.user).create(product_id, request.data)
        return Response({**data, "user_level": user_level}, status=status.HTTP_201_CREATED)

    @object_permission(PermissionLevel.READ_ONLY)
    def retrieve(self, request, product_id, pk, user_level):
        return Response({**TestRunService(request.user).retrieve(pk), "user_level": user_level})

    @object_permission(PermissionLevel.EDIT_ONLY)
    def partial_update(self, request, product_id, pk, user_level):
        return Response({**TestRunService(request.user).update(pk, request.data), "user_level": user_level})

    @object_permission(PermissionLevel.FULL_PERMISSION)
    def destroy(self, request, product_id, pk, user_level):
        TestRunService(request.user).delete(pk)
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True)
    @object_permission(PermissionLevel.READ_ONLY)
    def csv(self, request, product_id, pk, user_level):
        """Download the results as a file for a spreadsheet"""
        response = HttpResponse(ReportService.get_csv(pk), content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = content_disposition_header(True, ReportService.get_file_name(pk))
        return response


@extend_schema_view(
    retrieve=describe(
        summary="Get a result",
        description="With the test case version to run, and the bugs found in it.",
        responses=ResultDetailSerializer,
    ),
    partial_update=describe(
        summary="Record a result",
        description="Anything left out stays as it is. Setting a finished status records who did it and when.\n\n"
                    "Some people can only read test runs, but can still write notes. They get 403 when they send a "
                    "new status.",
        request=TestCaseResultSerializer,
        responses=ResultDetailSerializer,
    ),
)
class TestCaseResultViewSet(ApiMixin, viewsets.GenericViewSet):
    """
    Class handling the results of a test run. The list of results comes with the test run

    Users with the additive test_run_note permission can read a test run, and write notes, but not set the status.
    Reading a result also gives the bugs found in it, and the user's bug level, so the page can offer to log one.
    """

    @object_permission(PermissionLevel.READ_ONLY)
    def retrieve(self, request, product_id, test_run_id, pk, user_level):
        return Response({
            **TestRunService.retrieve_result(pk),
            **BugService(request.user).get_for_result(pk, product_id),
            "can_write_notes": user_level >= PermissionLevel.EDIT_ONLY or has_additive_permission(
                request.user, "test_run", "test_run_note", product_id,
            ),
            "user_level": user_level,
        })

    @object_permission(PermissionLevel.EDIT_ONLY, additive_permission="test_run_note")
    def partial_update(self, request, product_id, test_run_id, pk, user_level):
        data = TestRunService(request.user).update_result(pk, request.data, user_level)
        return Response({
            **data,
            **BugService(request.user).get_for_result(pk, product_id),
            "can_write_notes": True,
            "user_level": user_level,
        })
