from rest_framework.permissions import BasePermission, SAFE_METHODS

class IsAdminOrReadOnly(BasePermission):
    """
    GET/HEAD/OPTIONS — всем.
    POST/PUT/PATCH/DELETE — только админам (is_staff).
    """
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        return bool(request.user and request.user.is_authenticated and request.user.is_staff)

class IsStaffOrOwner(BasePermission):
    """
    Для выдач: staff видит/меняет всё, обычный пользователь — только свои записи.
    """
    def has_object_permission(self, request, view, obj):
        if request.user and request.user.is_authenticated and request.user.is_staff:
            return True
        return obj.user_id == getattr(request.user, "id", None)
