from uuid import UUID

from django.contrib.auth.models import User
from django.db.models import Max, QuerySet

from Bathynomus.models.object_assignment.object_assignment import ObjectAssignment
from Bathynomus.models.user import UserGroup


def get_user_groups(user: User, product_id: UUID | None = None) -> QuerySet[UserGroup]:
    """Get the user's live group memberships - only those with access to the product, when there is one"""
    user_groups = UserGroup.objects.filter(
        is_deleted=False,
        group__is_deleted=False,
        permission_set__is_deleted=False,
        username=user,
    )
    if product_id is None:
        return user_groups

    return user_groups.filter(
        group_id__in=ObjectAssignment.objects.filter(
            is_deleted=False,
            group_id__isnull=False,
            product_id=product_id,
        ).values("group_id")
    )


def get_user_level(user: User, permission: str, product_id: UUID | None = None) -> int | None:
    """
    Get the user's highest level for a permission set field, or None when they have no matching group

    Without a product_id this is their highest level in any group. That is not enough to let them change something
    inside a product, as the level could come from a group that has no access to it.
    """
    return get_user_groups(user, product_id).aggregate(
        level=Max(f"permission_set__{permission}"),
    )["level"]


def has_additive_permission(user: User, permission: str, additive_permission: str, product_id: UUID) -> bool:
    """
    Check if a user who can read the object also has the additive permission

    Both have to come from the same permission set
    """
    return get_user_groups(user, product_id).filter(
        **{
            f"permission_set__{permission}__gte": 1,
            f"permission_set__{additive_permission}__gte": 1,
        },
    ).exists()
