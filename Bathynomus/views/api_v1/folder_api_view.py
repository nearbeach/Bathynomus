"""Module providing the api for folders"""

from rest_framework import status, viewsets
from rest_framework.response import Response

from Bathynomus.decorators.check_user_permissions.destination_permission import destination_permission
from Bathynomus.decorators.check_user_permissions.object_permission import object_permission
from Bathynomus.serializers.folder_serializer import ProductQuerySerializer
from Bathynomus.services.FolderService import FolderService
from Bathynomus.utils.enums.permission_enum import PermissionLevel
from Bathynomus.views.api_v1.base import ApiMixin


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
