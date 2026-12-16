from rest_framework.permissions import BasePermission


class IsSchoolAccount(BasePermission):
    """School APIs are for school users, never the separate platform account."""

    def has_permission(self, request, view):
        user = request.user
        return bool(
            user and user.is_authenticated and not user.is_superuser
            and user.school_id and user.school.status == "active"
        )
