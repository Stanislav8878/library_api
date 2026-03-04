"""Custom DRF permission classes for the catalog app."""
from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsAdminOrReadOnly(BasePermission):
    """Allow read for authenticated users, write only for staff.

    - SAFE_METHODS (GET/HEAD/OPTIONS): any authenticated user
    - POST/PUT/PATCH/DELETE: only `is_staff`
    """

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return bool(request.user and request.user.is_authenticated)
        return bool(request.user and request.user.is_authenticated and request.user.is_staff)


class IsStaffOrOwner(BasePermission):
    """Object-level access for loans.

    - staff: full access
    - regular authenticated user: only their own `Loan` objects

    Note: this permission is intended to be used together with `IsAuthenticated`,
    because it does not restrict unauthenticated requests in `has_permission()`.
    """

    def has_object_permission(self, request, view, obj):
        """Return True if the request user is staff or the owner of the object."""
        if request.user and request.user.is_authenticated and request.user.is_staff:
            return True
        return obj.user_id == getattr(request.user, "id", None)
