from rest_framework.permissions import BasePermission


class IsOwnerPermission(BasePermission):
    """Only allow access to objects owned by the requesting user."""

    def has_object_permission(self, request, view, obj):
        return obj.user_id == request.user.id
