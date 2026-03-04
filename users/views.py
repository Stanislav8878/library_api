"""Auth and user-related API views."""
from django.contrib.auth.models import User
from rest_framework import generics, permissions

from .serializers import RegisterSerializer, UserPublicSerializer


class RegisterView(generics.CreateAPIView):
    """Register a new user (no auth required)."""

    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]


class MeView(generics.RetrieveAPIView):
    """Return the currently authenticated user's data (JWT required)."""

    permission_classes = [permissions.IsAuthenticated]
    serializer_class = UserPublicSerializer

    def get_object(self):
        """Return request.user (used as the object for RetrieveAPIView)."""
        return self.request.user


class UsersListView(generics.ListAPIView):
    """List all users (staff-only).

    This endpoint is handy for admin/testing, but should be protected in production.
    """

    queryset = User.objects.all().order_by("id")
    serializer_class = UserPublicSerializer
    permission_classes = [permissions.IsAdminUser]
