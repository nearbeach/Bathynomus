"""Module providing the api for products"""

from rest_framework import status, viewsets
from rest_framework.response import Response

from Bathynomus.decorators.check_user_permissions.destination_permission import destination_permission
from Bathynomus.decorators.check_user_permissions.object_permission import object_permission
from Bathynomus.serializers.product_serializer import ProductSerializer
from Bathynomus.services.ProductService import ProductService
from Bathynomus.utils.enums.permission_enum import PermissionLevel
from Bathynomus.views.api_v1.base import ApiMixin


class ProductViewSet(ApiMixin, viewsets.GenericViewSet):
    """
    Class handling crud for products

    A single product comes with "user_level", so the frontend knows what to offer the user.
    """

    # No permission needed - this only lists what the user can read, which can be nothing
    def list(self, request):
        products = ProductService(request.user).get_list(request.query_params.get("search", "").strip())
        page = self.paginate_queryset(products)
        return self.get_paginated_response(ProductSerializer(page, many=True).data)

    @destination_permission(PermissionLevel.ADD_AND_EDIT)
    def create(self, request, user_level):
        data = ProductService(request.user).create(request.data)
        return Response(data, status=status.HTTP_201_CREATED)

    @object_permission(PermissionLevel.READ_ONLY)
    def retrieve(self, request, pk, user_level):
        data = ProductService(request.user).retrieve(pk)
        return Response({**data, "user_level": user_level})

    @object_permission(PermissionLevel.EDIT_ONLY)
    def partial_update(self, request, pk, user_level):
        data = ProductService(request.user).update(pk, request.data)
        return Response({**data, "user_level": user_level})

    @object_permission(PermissionLevel.FULL_PERMISSION)
    def destroy(self, request, pk, user_level):
        ProductService(request.user).delete(pk)
        return Response(status=status.HTTP_204_NO_CONTENT)
