from django.contrib.auth.models import User
from rest_framework import generics, permissions

from .serializers import RegisterSerializer, UserPublicSerializer


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]


class MeView(generics.RetrieveAPIView):
    """
    Возвращает данные текущего пользователя (JWT required).
    drf-spectacular корректно строит схему, т.к. есть serializer_class.
    """
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = UserPublicSerializer

    def get_object(self):
        return self.request.user


class UsersListView(generics.ListAPIView):
    queryset = User.objects.all().order_by("id")
    serializer_class = UserPublicSerializer
    permission_classes = [permissions.IsAdminUser]
