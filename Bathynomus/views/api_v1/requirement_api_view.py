"""Module providing the api for the requirements of a product"""

from drf_spectacular.utils import extend_schema_view
from rest_framework import status, viewsets
from rest_framework.response import Response

from Bathynomus.decorators.check_user_permissions.object_permission import object_permission
from Bathynomus.serializers.requirement_serializer import ChangeRequirementSerializer, RequirementQuerySerializer
from Bathynomus.serializers.schema_serializer import RequirementDetailSerializer, RequirementPageSerializer
from Bathynomus.services.RequirementService import RequirementService
from Bathynomus.utils.api.schema import describe
from Bathynomus.utils.enums.permission_enum import PermissionLevel
from Bathynomus.views.api_v1.base import ApiMixin


@extend_schema_view(
    list=describe(
        summary="List the requirements of a product",
        description="By title, with how well each one is covered.",
        parameters=[RequirementQuerySerializer],
        responses=RequirementPageSerializer,
    ),
    create=describe(
        summary="Create a requirement",
        description="test_cases are the test cases that cover it. They have to be in the same product.",
        request=ChangeRequirementSerializer,
        responses={201: RequirementDetailSerializer},
    ),
    retrieve=describe(
        summary="Get a requirement",
        description="With the last result of each test case that covers it, and the bugs found in them.",
        responses=RequirementDetailSerializer,
    ),
    partial_update=describe(
        summary="Change a requirement",
        description="Anything left out stays as it is. test_cases replaces every test case that covers it.",
        request=ChangeRequirementSerializer,
        responses=RequirementDetailSerializer,
    ),
    destroy=describe(
        summary="Delete a requirement", description="Its test cases stay as they are.", responses={204: None},
    ),
)
class RequirementViewSet(ApiMixin, viewsets.GenericViewSet):
    """
    Class handling crud for the requirements of a product

    The list can have a search on the title and a status, e.g. ?search=login&status=2
    """

    @object_permission(PermissionLevel.READ_ONLY)
    def list(self, request, product_id, user_level):
        query = RequirementQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        service = RequirementService(request.user)
        requirements = service.get_list(
            product_id,
            query.validated_data["search"].strip(),
            query.validated_data.get("status"),
        )
        page = self.paginate_queryset(requirements)
        response = self.get_paginated_response(service.serialize_list(page))
        response.data.update({"product": service.get_product(product_id), "user_level": user_level})
        return response

    @object_permission(PermissionLevel.ADD_AND_EDIT)
    def create(self, request, product_id, user_level):
        data = RequirementService(request.user).create(product_id, request.data)
        return Response({**data, "user_level": user_level}, status=status.HTTP_201_CREATED)

    @object_permission(PermissionLevel.READ_ONLY)
    def retrieve(self, request, product_id, pk, user_level):
        return Response({**RequirementService(request.user).retrieve(pk), "user_level": user_level})

    @object_permission(PermissionLevel.EDIT_ONLY)
    def partial_update(self, request, product_id, pk, user_level):
        return Response({**RequirementService(request.user).update(pk, request.data), "user_level": user_level})

    @object_permission(PermissionLevel.FULL_PERMISSION)
    def destroy(self, request, product_id, pk, user_level):
        RequirementService(request.user).delete(pk)
        return Response(status=status.HTTP_204_NO_CONTENT)
