"""Module providing the api for test cases and their versions"""

from drf_spectacular.utils import extend_schema_view
from rest_framework import status, viewsets
from rest_framework.response import Response

from Bathynomus.decorators.check_user_permissions.destination_permission import destination_permission
from Bathynomus.decorators.check_user_permissions.object_permission import object_permission
from Bathynomus.serializers.folder_serializer import ProductQuerySerializer
from Bathynomus.serializers.schema_serializer import TestCaseDetailSerializer, TestCaseVersionListSerializer, conflict
from Bathynomus.serializers.test_case_serializer import (
    NewTestCaseSerializer,
    TestCaseListSerializer,
    TestCaseSerializer,
    TestCaseVersionSerializer,
    UpdateTestCaseSerializer,
)
from Bathynomus.services.TestCaseService import TestCaseService
from Bathynomus.utils.api.schema import describe
from Bathynomus.utils.enums.permission_enum import PermissionLevel
from Bathynomus.views.api_v1.base import ApiMixin


@extend_schema_view(
    list=describe(
        summary="List the test cases of a product",
        description="By title. With a folder, only the test cases directly inside it.",
        parameters=[ProductQuerySerializer],
        responses=TestCaseListSerializer(many=True),
    ),
    create=describe(
        summary="Create a test case",
        description="This creates version 1. The product is the product of the folder.",
        request=NewTestCaseSerializer,
        responses={201: TestCaseSerializer},
    ),
    retrieve=describe(summary="Get a test case, with its current version", responses=TestCaseDetailSerializer),
    partial_update=describe(
        summary="Change a test case",
        description="Anything left out stays as it is. A change to the content creates a new version, and steps "
                    "replaces every step. Moving it to another folder of the same product does not.\n\n"
                    "A change to the content needs version_number, the version you changed. If somebody else saved a "
                    "newer version first, the answer is 409 and nothing is saved.",
        request=UpdateTestCaseSerializer,
        responses={200: TestCaseDetailSerializer, 409: conflict("Somebody else saved a newer version first")},
    ),
    destroy=describe(
        summary="Delete a test case", description="Test runs keep the versions they have.", responses={204: None},
    ),
)
class TestCaseViewSet(ApiMixin, viewsets.GenericViewSet):
    """
    Class handling crud for test cases

    The list needs a product, e.g. /api/v1/test_case/?product=<product_id>, and can have a folder and a search.
    """

    @destination_permission(PermissionLevel.READ_ONLY)
    def list(self, request, user_level):
        query = ProductQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        test_cases = TestCaseService(request.user).get_list(
            query.validated_data["product"],
            query.validated_data.get("folder"),
            query.validated_data["search"],
        )
        page = self.paginate_queryset(test_cases)
        return self.get_paginated_response(TestCaseListSerializer(page, many=True).data)

    @destination_permission(PermissionLevel.ADD_AND_EDIT)
    def create(self, request, user_level):
        return Response(TestCaseService(request.user).create(request.data), status=status.HTTP_201_CREATED)

    @object_permission(PermissionLevel.READ_ONLY)
    def retrieve(self, request, pk, user_level):
        data = TestCaseService(request.user).retrieve(pk)
        return Response({**data, "user_level": user_level})

    @object_permission(PermissionLevel.EDIT_ONLY)
    def partial_update(self, request, pk, user_level):
        data = TestCaseService(request.user).update(pk, request.data)
        return Response({**data, "user_level": user_level})

    @object_permission(PermissionLevel.FULL_PERMISSION)
    def destroy(self, request, pk, user_level):
        TestCaseService(request.user).delete(pk)
        return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema_view(
    list=describe(summary="List the versions of a test case", responses=TestCaseVersionListSerializer),
    retrieve=describe(summary="Get one version of a test case", responses=TestCaseVersionSerializer),
)
class TestCaseVersionViewSet(ApiMixin, viewsets.GenericViewSet):
    """Class handling the history of a test case. A version can only be read"""

    @object_permission(PermissionLevel.READ_ONLY)
    def list(self, request, test_case_id, user_level):
        return Response({"results": TestCaseService.get_versions(test_case_id)})

    @object_permission(PermissionLevel.READ_ONLY)
    def retrieve(self, request, test_case_id, pk, user_level):
        return Response(TestCaseService.get_version(test_case_id, pk))
