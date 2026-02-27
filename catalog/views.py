from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter

from .models import Author, Book, Loan
from .serializers import (
    AuthorSerializer,
    BookSerializer,
    LoanSerializer,
    ReturnLoanSerializer,
)


class IsAdminOrReadOnly(permissions.BasePermission):
    """
    Разрешаем чтение всем авторизованным, а изменения только staff/superuser.
    """

    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return request.user and request.user.is_authenticated
        return request.user and request.user.is_staff


class AuthorViewSet(viewsets.ModelViewSet):
    queryset = Author.objects.all().order_by("id")
    serializer_class = AuthorSerializer
    permission_classes = (IsAdminOrReadOnly,)


class BookViewSet(viewsets.ModelViewSet):
    queryset = Book.objects.select_related("author").all().order_by("id")
    serializer_class = BookSerializer
    permission_classes = (IsAdminOrReadOnly,)

    filter_backends = (DjangoFilterBackend, SearchFilter)
    filterset_fields = ("genre", "author")
    search_fields = ("title", "isbn", "author__full_name")

    def get_queryset(self):
        qs = super().get_queryset()
        available = self.request.query_params.get("available")
        if available is None:
            return qs

        if available.lower() in ("1", "true", "yes", "y"):
            return qs.filter(available_copies__gt=0)
        if available.lower() in ("0", "false", "no", "n"):
            return qs.filter(available_copies=0)

        return qs


class LoanViewSet(viewsets.ModelViewSet):
    """
    staff: полный доступ ко всем выдачам
    user: создаёт выдачу себе, видит список только своих,
          но для получения/возврата чужих получает 403 (а не 404)
    """

    queryset = Loan.objects.select_related("book", "user").all().order_by("-id")
    serializer_class = LoanSerializer
    permission_classes = (permissions.IsAuthenticated,)
    filter_backends = (DjangoFilterBackend,)
    filterset_fields = ("book", "user")

    def get_queryset(self):
        qs = super().get_queryset()

        # ВАЖНО:
        # чтобы чужие объекты находились и отдавали 403, а не 404,
        # возвращаем полный queryset (ограничение сделаем в permission-логике ниже)
        return qs

    def list(self, request, *args, **kwargs):
        # список обычному пользователю — только свои
        qs = self.get_queryset()
        if not request.user.is_staff:
            qs = qs.filter(user=request.user)
        self.queryset = qs
        return super().list(request, *args, **kwargs)

    def retrieve(self, request, *args, **kwargs):
        obj = self.get_object()
        if (not request.user.is_staff) and obj.user_id != request.user.id:
            return Response(status=status.HTTP_403_FORBIDDEN)
        return super().retrieve(request, *args, **kwargs)

    def perform_create(self, serializer):
        # staff может указать user явно, обычный пользователь — только себя
        if self.request.user.is_staff:
            serializer.save()
        else:
            serializer.save(user=self.request.user)

    @action(detail=True, methods=["post"], url_path="return")
    def return_book(self, request, pk=None):
        loan = self.get_object()

        # Теперь это будет 403, а не 404
        if (not request.user.is_staff) and loan.user_id != request.user.id:
            return Response(status=status.HTTP_403_FORBIDDEN)

        serializer = ReturnLoanSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(loan=loan)

        return Response(LoanSerializer(loan).data, status=status.HTTP_200_OK)
