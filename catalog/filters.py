import django_filters
from .models import Book, Loan

class BookFilter(django_filters.FilterSet):
    title = django_filters.CharFilter(field_name="title", lookup_expr="icontains")
    genre = django_filters.CharFilter(field_name="genre", lookup_expr="icontains")
    author = django_filters.NumberFilter(field_name="author_id")
    author_name = django_filters.CharFilter(field_name="author__full_name", lookup_expr="icontains")
    isbn = django_filters.CharFilter(field_name="isbn", lookup_expr="icontains")
    available = django_filters.BooleanFilter(method="filter_available")

    def filter_available(self, queryset, name, value):
        if value is True:
            return queryset.filter(available_copies__gt=0)
        if value is False:
            return queryset.filter(available_copies=0)
        return queryset

    class Meta:
        model = Book
        fields = ["title", "genre", "author", "author_name", "isbn", "available"]

class LoanFilter(django_filters.FilterSet):
    user = django_filters.NumberFilter(field_name="user_id")
    book = django_filters.NumberFilter(field_name="book_id")
    returned = django_filters.BooleanFilter(method="filter_returned")

    def filter_returned(self, queryset, name, value):
        if value is True:
            return queryset.filter(returned_at__isnull=False)
        if value is False:
            return queryset.filter(returned_at__isnull=True)
        return queryset

    class Meta:
        model = Loan
        fields = ["user", "book", "returned"]
