from django.contrib.auth.models import User
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response

from .filters import BookFilter, LoanFilter
from .models import Author, Book, Loan
from .permissions import IsAdminOrReadOnly, IsStaffOrOwner
from .serializers import (
    AuthorSerializer,
    BookSerializer,
    LoanSerializer,
    ReturnLoanSerializer,
)

class AuthorViewSet(viewsets.ModelViewSet):
    queryset = Author.objects.all()
    serializer_class = AuthorSerializer
    permission_classes = [IsAdminOrReadOnly]
    search_fields = ["full_name"]
    ordering_fields = ["full_name", "id"]

class BookViewSet(viewsets.ModelViewSet):
    queryset = Book.objects.select_related("author").all()
    serializer_class = BookSerializer
    permission_classes = [IsAdminOrReadOnly]
    filterset_class = BookFilter
    search_fields = ["title", "isbn", "genre", "author__full_name"]
    ordering_fields = ["title", "genre", "available_copies", "id"]

class LoanViewSet(viewsets.ModelViewSet):
    queryset = Loan.objects.select_related("book", "user").all()
    serializer_class = LoanSerializer
    filterset_class = LoanFilter
    ordering_fields = ["issued_at", "returned_at", "id"]

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            return [permissions.IsAuthenticated()]
        if self.action in ["create", "return_book"]:
            return [permissions.IsAuthenticated()]
        if self.action in ["update", "partial_update", "destroy"]:
            return [permissions.IsAdminUser()]
        return [permissions.IsAuthenticated()]

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user.is_authenticated and user.is_staff:
            return qs
        return qs.filter(user=user)

    def perform_create(self, serializer):
        """
        Обычный пользователь может выдавать только себе.
        Staff может указать любого user.
        """
        user = self.request.user
        if user.is_staff:
            serializer.save()
        else:
            serializer.save(user=user)

    @action(detail=True, methods=["post"], url_path="return")
    def return_book(self, request, pk=None):
        loan = self.get_object()

        # object-level permission: staff or owner
        perm = IsStaffOrOwner()
        if not perm.has_object_permission(request, self, loan):
            return Response({"detail": "Forbidden"}, status=status.HTTP_403_FORBIDDEN)

        serializer = ReturnLoanSerializer(data=request.data or {})
        serializer.is_valid(raise_exception=True)
        serializer.save(loan=loan)
        return Response(LoanSerializer(loan).data, status=status.HTTP_200_OK)
