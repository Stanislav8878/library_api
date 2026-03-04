"""API views (ViewSets) for the library catalog.

This module exposes CRUD endpoints for:
- Authors
- Books
- Loans (book issues / returns)

Security notes:
- Authors/Books: only staff can modify, authenticated users can read.
- Loans: staff can manage any loan; a regular authenticated user can only
  access and mutate *their own* loans. Foreign objects must return **403**
  (not 404), so the queryset is intentionally not filtered in `get_queryset()`.
"""
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import permissions, viewsets
from rest_framework.decorators import action
from rest_framework.filters import SearchFilter
from rest_framework.response import Response

from .models import Author, Book, Loan
from .permissions import IsAdminOrReadOnly, IsStaffOrOwner
from .serializers import AuthorSerializer, BookSerializer, LoanSerializer, ReturnLoanSerializer


class AuthorViewSet(viewsets.ModelViewSet):
    """CRUD for authors.

    Read доступен любому авторизованному пользователю.
    Создание/изменение/удаление — только staff.
    """

    queryset = Author.objects.all().order_by("id")
    serializer_class = AuthorSerializer
    permission_classes = (IsAdminOrReadOnly,)


class BookViewSet(viewsets.ModelViewSet):
    """CRUD for books with basic filtering/search.

    Read доступен любому авторизованному пользователю.
    Создание/изменение/удаление — только staff.
    """

    queryset = Book.objects.select_related("author").all().order_by("id")
    serializer_class = BookSerializer
    permission_classes = (IsAdminOrReadOnly,)

    filter_backends = (DjangoFilterBackend, SearchFilter)
    filterset_fields = ("genre", "author")
    search_fields = ("title", "isbn", "author__full_name")

    def get_queryset(self):
        """Optionally filter by availability (`?available=true/false`)."""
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
    """CRUD for loans (book issues) + custom return action.

    Permissions:
    - staff: full access to all loans
    - regular user: can only access/update/delete *own* loans

    Important: we keep a **full** queryset in `get_queryset()` so that attempts to
    access чужие объекты возвращали **403**, а не **404**. Filtering happens in:
    - `list()` (shows only own loans for regular users)
    - `IsStaffOrOwner` (object-level checks for retrieve/update/partial_update/destroy/return)
    """

    queryset = Loan.objects.select_related("book", "user").all().order_by("-id")
    serializer_class = LoanSerializer
    permission_classes = (permissions.IsAuthenticated, IsStaffOrOwner)
    filter_backends = (DjangoFilterBackend,)
    filterset_fields = ("book", "user")

    def get_queryset(self):
        """Return full queryset (do NOT filter by user here).

        This is intentional: we want object-level permission to raise 403 for чужие
        записи instead of hiding them behind a 404.
        """
        return super().get_queryset()

    def list(self, request, *args, **kwargs):
        """List loans.

        Regular user sees only own loans; staff sees all.
        """
        qs = self.get_queryset()
        if not request.user.is_staff:
            qs = qs.filter(user=request.user)

        # DRF reads `self.queryset` inside `super().list()`.
        self.queryset = qs
        return super().list(request, *args, **kwargs)

    def perform_create(self, serializer):
        """Create a new loan.

        staff may specify `user` explicitly;
        regular user always creates a loan for themselves.
        """
        if self.request.user.is_staff:
            serializer.save()
        else:
            serializer.save(user=self.request.user)

    @action(detail=True, methods=["post"], url_path="return")
    def return_book(self, request, pk=None):
        """Mark a loan as returned and increment available copies."""
        loan = self.get_object()  # object-level permission is enforced here

        serializer = ReturnLoanSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(loan=loan)

        return Response(LoanSerializer(loan).data)
