from uuid import UUID

from django.contrib.auth.models import User
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from Bathynomus.models.product import Product
from Bathynomus.models.test_case.folder import Folder
from Bathynomus.models.test_case.test_case import TestCase
from Bathynomus.serializers.folder_serializer import FolderSerializer
from Bathynomus.utils.api.check_product_level import check_product_level
from Bathynomus.utils.api.conflict import Conflict
from Bathynomus.utils.enums.permission_enum import PermissionLevel


class FolderService:
    """Service to help create, read, update, and delete the folders of a product"""

    def __init__(self, user: User):
        self.user = user

    def get_list(self, product_id: UUID) -> dict:
        """Get every folder in the product, together with what the user can do there"""
        _, user_level = check_product_level(
            self.user, "folder", ("product", product_id), PermissionLevel.READ_ONLY,
        )
        folders = Folder.objects.filter(product_id=product_id, is_deleted=False).order_by("folder_name", "pk")

        return {
            "product": Product.objects.values("id", "title").get(pk=product_id),
            "user_level": user_level,
            "results": FolderSerializer(folders, many=True).data,
        }

    def create(self, data: dict) -> dict:
        serializer = FolderSerializer(data=data)
        serializer.is_valid(raise_exception=True)
        product = serializer.validated_data["product"]
        check_product_level(self.user, "folder", ("product", product.pk), PermissionLevel.ADD_AND_EDIT)

        with transaction.atomic():
            parents = self._lock_folders(product.pk)
            self._check_parent(serializer.validated_data.get("parent_folder"), parents)
            serializer.save(creation_user=self.user, change_user=self.user)
        return serializer.data

    def update(self, folder_id: UUID | str, data: dict) -> dict:
        """Rename a folder, or move it into another folder of the same product"""
        with transaction.atomic():
            parents = self._lock_folders(Folder.objects.values_list("product_id", flat=True).get(pk=folder_id))
            folder = Folder.objects.get(pk=folder_id, is_deleted=False)
            serializer = FolderSerializer(folder, data=data, partial=True)
            serializer.is_valid(raise_exception=True)
            if "parent_folder" in serializer.validated_data:
                self._check_parent(serializer.validated_data["parent_folder"], parents, folder)
            serializer.save(change_user=self.user)
        return serializer.data

    def delete(self, folder_id: UUID | str) -> None:
        """Only an empty folder can be deleted, so test cases never disappear by accident"""
        with transaction.atomic():
            folder = Folder.objects.select_for_update().get(pk=folder_id, is_deleted=False)
            if (
                Folder.objects.filter(parent_folder=folder, is_deleted=False).exists()
                or TestCase.objects.filter(folder=folder, is_deleted=False).exists()
            ):
                raise Conflict("This folder is not empty.")

            Folder.objects.filter(pk=folder.pk).update(
                is_deleted=True,
                change_user=self.user,
                date_modified=timezone.now(),
            )

    @staticmethod
    def _lock_folders(product_id: UUID) -> dict[UUID, UUID | None]:
        """
        Lock every folder in the product, and get the parent of each one

        Two moves at the same time could otherwise put two folders inside each other. The order has to be the same
        every time, or the two could keep waiting for each other.
        """
        return dict(
            Folder.objects.select_for_update().filter(
                product_id=product_id,
                is_deleted=False,
            ).order_by("pk").values_list("pk", "parent_folder_id")
        )

    @staticmethod
    def _check_parent(
        parent: Folder | None,
        parents: dict[UUID, UUID | None],
        folder: Folder | None = None,
    ) -> None:
        """Check that the parent is in the same product, and is not the folder itself or anything inside it"""
        if parent is None:
            return

        if parent.pk not in parents:
            raise ValidationError({"parent_folder": ["This folder is not in the same product."]})

        current = parent.pk
        while folder is not None and current is not None:
            if current == folder.pk:
                raise ValidationError({"parent_folder": ["A folder can not be moved into itself."]})
            current = parents.get(current)
