from uuid import UUID

from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import Exists, OuterRef, QuerySet
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from Bathynomus.models.object_assignment.object_assignment import ObjectAssignment
from Bathynomus.models.permission.group import Group
from Bathynomus.models.product import Product
from Bathynomus.serializers.product_serializer import NewProductSerializer, ProductSerializer
from Bathynomus.utils.api.get_user_level import get_user_groups
from Bathynomus.utils.enums.permission_enum import PermissionLevel


class ProductService:
    """
    Service to help create, read, update, and delete products

    The views check the user's permission on a single product. Lists, and the groups used for a new product, have no
    product to check yet - so those are checked in here.
    """

    def __init__(self, user: User):
        self.user = user

    def get_creation_groups(self) -> QuerySet[Group]:
        """Get the groups the user can create products for"""
        return Group.objects.filter(
            pk__in=get_user_groups(self.user).filter(
                permission_set__product__gte=PermissionLevel.ADD_AND_EDIT,
            ).values("group_id"),
        ).order_by("name", "pk")

    def get_list(self, search: str = "") -> QuerySet[Product]:
        """Get the products the user can read"""
        products = Product.objects.filter(
            Exists(ObjectAssignment.objects.filter(
                is_deleted=False,
                product_id=OuterRef("pk"),
                group_id__in=get_user_groups(self.user).filter(
                    permission_set__product__gte=PermissionLevel.READ_ONLY,
                ).values("group_id"),
            )),
            is_deleted=False,
        ).order_by("title", "pk")

        return products.filter(title__icontains=search) if search else products

    def retrieve(self, product_id: UUID | str) -> dict:
        return ProductSerializer(Product.objects.get(pk=product_id, is_deleted=False)).data

    def create(self, data: dict) -> dict:
        """Create a product, and give the groups access to it"""
        serializer = NewProductSerializer(data=data)
        serializer.is_valid(raise_exception=True)

        # The user's level can come from any group, so make sure they are allowed to use these ones
        group_list = set(serializer.validated_data.pop("group_list"))
        if not group_list <= set(self.get_creation_groups()):
            raise ValidationError({"group_list": ["You can not create products for one or more of these groups."]})

        users = {"creation_user": self.user, "change_user": self.user}
        with transaction.atomic():
            product = serializer.save(**users)
            ObjectAssignment.objects.bulk_create([
                ObjectAssignment(product=product, group=group, **users) for group in group_list
            ])

        return ProductSerializer(product).data

    def update(self, product_id: UUID | str, data: dict) -> dict:
        serializer = ProductSerializer(
            Product.objects.get(pk=product_id, is_deleted=False),
            data=data,
            partial=True,
        )
        serializer.is_valid(raise_exception=True)
        serializer.save(change_user=self.user)
        return serializer.data

    def delete(self, product_id: UUID | str) -> None:
        """Products are only marked as deleted, which hides everything inside them too"""
        Product.objects.filter(pk=product_id).update(
            is_deleted=True,
            change_user=self.user,
            date_modified=timezone.now(),
        )
