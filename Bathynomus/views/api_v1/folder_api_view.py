"""Module providing the api for folders"""

from drf_spectacular.utils import OpenApiParameter, OpenApiTypes, extend_schema_view
from rest_framework import status, viewsets
from rest_framework.response import Response

from Bathynomus.decorators.check_user_permissions.destination_permission import destination_permission
from Bathynomus.decorators.check_user_permissions.object_permission import object_permission
from Bathynomus.serializers.folder_serializer import FolderSerializer, ProductQuerySerializer
from Bathynomus.serializers.schema_serializer import FolderListSerializer, conflict
from Bathynomus.services.FolderService import FolderService
from Bathynomus.utils.api.schema import describe
from Bathynomus.utils.enums.permission_enum import PermissionLevel
from Bathynomus.views.api_v1.base import ApiMixin


@extend_schema_view(
    list=describe(
        summary="List the folders of a product",
        description="Every folder, without pages.",
        parameters=[OpenApiParameter("product", OpenApiTypes.UUID, required=True, description="The id of the product")],
        responses=FolderListSerializer,
    ),
    create=describe(
        summary="Create a folder",
        description="parent_folder puts it inside another folder of the same product.",
        request=FolderSerializer,
        responses={201: FolderSerializer},
    ),
    partial_update=describe(
        summary="Rename or move a folder",
        description="The product can not be changed. A folder can not go inside itself, or inside a folder in it.",
        request=FolderSerializer,
        responses=FolderSerializer,
    ),
    destroy=describe(
        summary="Delete a folder",
        responses={204: None, 409: conflict("The folder is not empty")},
    ),
)
class FolderViewSet(ApiMixin, viewsets.GenericViewSet):
    """
    Class handling crud for folders

    The list needs a product, e.g. /api/v1/folder/?product=<product_id>. It has every folder of the product, without
    pages, as the frontend needs all of them to draw the tree.
    """

    @destination_permission(PermissionLevel.READ_ONLY)
    def list(self, request, user_level):
        query = ProductQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        return Response(FolderService(request.user).get_list(query.validated_data["product"]))

    @destination_permission(PermissionLevel.ADD_AND_EDIT)
    def create(self, request, user_level):
        return Response(FolderService(request.user).create(request.data), status=status.HTTP_201_CREATED)

    @object_permission(PermissionLevel.EDIT_ONLY)
    def partial_update(self, request, pk, user_level):
        return Response(FolderService(request.user).update(pk, request.data))

    @object_permission(PermissionLevel.FULL_PERMISSION)
    def destroy(self, request, pk, user_level):
        FolderService(request.user).delete(pk)
        return Response(status=status.HTTP_204_NO_CONTENT)
