from django.contrib.auth.models import User


def get_user_name(user: User | None) -> str | None:
    """Get the name to show for a user"""
    return (user.get_full_name() or user.get_username()) if user else None
