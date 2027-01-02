"""Module providing the api for the bugs of a product"""

from drf_spectacular.utils import extend_schema_view
from rest_framework import status, viewsets
from rest_framework.response import Response

from Bathynomus.decorators.check_user_permissions.object_permission import object_permission
from Bathynomus.serializers.bug_serializer import BugQuerySerializer, ChangeBugSerializer
from Bathynomus.serializers.schema_serializer import BugDetailSerializer, BugPageSerializer, conflict
from Bathynomus.services.BugService import BugService
from Bathynomus.utils.api.schema import describe
from Bathynomus.utils.enums.permission_enum import PermissionLevel
from Bathynomus.views.api_v1.base import ApiMixin


@extend_schema_view(
    list=describe(
        summary="List the bugs of a product",
        description="Newest first. The search looks at the title, and at the number (e.g. 12 or #12).",
        parameters=[BugQuerySerializer],
        responses=BugPageSerializer,
    ),
    create=describe(
        summary="Report a bug",
        description="Only title, steps_to_reproduce, expected_result, actual_result and environment are needed. "
                    "test_case_results links the bug to the results where it was found. They have to be in test runs "
                    "of the same product.",
        request=ChangeBugSerializer,
        responses={201: BugDetailSerializer},
    ),
    retrieve=describe(summary="Get a bug", responses=BugDetailSerializer),
    partial_update=describe(
        summary="Change a bug",
        description="Anything left out stays as it is.\n\n"
                    "- From status Resolved (4) on, a bug needs a resolution. Before that, the resolution is removed.\n"
                    "- Resolution Duplicate (1) needs duplicate_of: the number of another bug in this product.\n"
                    "- assigned_to has to be somebody from the assignees of the bug.\n"
                    "- Send expected_status, the status you saw, with a new status. If somebody else changed the "
                    "status first, the answer is 409 and nothing is saved.\n"
                    "- test_case_results replaces every result the bug is linked to.",
        request=ChangeBugSerializer,
        responses={200: BugDetailSerializer, 409: conflict("Somebody else changed the status first")},
    ),
    destroy=describe(summary="Delete a bug", responses={204: None}),
)
class BugViewSet(ApiMixin, viewsets.GenericViewSet):
    """
    Class handling crud for the bugs of a product

    The list can have a search on the title or number, a status, a severity and who has it, e.g.
    ?search=login&status=open&severity=0&assigned_to=none
    """

    @object_permission(PermissionLevel.READ_ONLY)
    def list(self, request, product_id, user_level):
        query = BugQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        service = BugService(request.user)
        bugs = service.get_list(
            product_id,
            query.validated_data["search"].strip(),
            query.validated_data.get("status"),
            query.validated_data.get("severity"),
            query.validated_data.get("assigned_to"),
        )
        page = self.paginate_queryset(bugs)
        response = self.get_paginated_response(service.serialize_list(page))
        response.data.update({
            "product": service.get_product(product_id),
            "assignees": service.get_assignees(product_id),
            "user_level": user_level,
        })
        return response

    @object_permission(PermissionLevel.ADD_AND_EDIT)
    def create(self, request, product_id, user_level):
        data = BugService(request.user).create(product_id, request.data)
        return Response({**data, "user_level": user_level}, status=status.HTTP_201_CREATED)

    @object_permission(PermissionLevel.READ_ONLY)
    def retrieve(self, request, product_id, pk, user_level):
        return Response({**BugService(request.user).retrieve(pk), "user_level": user_level})

    @object_permission(PermissionLevel.EDIT_ONLY)
    def partial_update(self, request, product_id, pk, user_level):
        return Response({**BugService(request.user).update(pk, request.data), "user_level": user_level})

    @object_permission(PermissionLevel.FULL_PERMISSION)
    def destroy(self, request, product_id, pk, user_level):
        BugService(request.user).delete(pk)
        return Response(status=status.HTTP_204_NO_CONTENT)
