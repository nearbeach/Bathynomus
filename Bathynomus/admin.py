"""Module providing the admin pages used to manage who has access to what"""

from django.contrib import admin

from Bathynomus.models.object_assignment.object_assignment import ObjectAssignment
from Bathynomus.models.permission.group import Group
from Bathynomus.models.permission.permission_set import PermissionSet
from Bathynomus.models.product import Product
from Bathynomus.models.user import UserGroup


class CommonInfoAdmin(admin.ModelAdmin):
    """
    Base for every model that extends CommonInfo

    Fills in who created and changed the object. Objects are deleted by ticking "is deleted", as a real delete would
    also delete everything that belongs to the object.
    """

    exclude = ("change_user", "creation_user")
    list_filter = ("is_deleted",)

    def has_delete_permission(self, request, obj=None):
        return False

    def save_model(self, request, obj, form, change):
        obj.change_user = request.user
        if not change:
            obj.creation_user = request.user
        super().save_model(request, obj, form, change)


@admin.register(Group)
class GroupAdmin(CommonInfoAdmin):
    """Admin page for groups"""

    list_display = ("name", "parent_group", "is_deleted")
    search_fields = ("name",)


@admin.register(PermissionSet)
class PermissionSetAdmin(CommonInfoAdmin):
    """Admin page for permission sets"""

    list_display = ("name", "product", "requirement", "bug", "test_case", "test_run", "is_deleted")
    search_fields = ("name",)


@admin.register(Product)
class ProductAdmin(CommonInfoAdmin):
    """Admin page for products"""

    list_display = ("title", "is_deleted")
    search_fields = ("title",)


@admin.register(UserGroup)
class UserGroupAdmin(CommonInfoAdmin):
    """Admin page for which users are in a group, and the permission set they have there"""

    list_display = ("username", "group", "permission_set", "group_leader", "is_deleted")
    list_select_related = ("username", "group", "permission_set")


@admin.register(ObjectAssignment)
class ObjectAssignmentAdmin(CommonInfoAdmin):
    """Admin page for which groups have access to a product"""

    list_display = ("product", "group", "assigned_user", "is_deleted")
    list_select_related = ("product", "group", "assigned_user")
