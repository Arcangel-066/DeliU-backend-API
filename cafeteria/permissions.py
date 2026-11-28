from rest_framework.permissions import BasePermission


class IsAdmin(BasePermission):
    message = "Se requieren permisos de administrador."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_staff)
