from django.db import transaction
from django.utils import timezone
from rest_framework import serializers

from .models import Author, Book, Loan


class AuthorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Author
        fields = ("id", "full_name", "birth_date")


class BookSerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(source="author.full_name", read_only=True)

    class Meta:
        model = Book
        fields = (
            "id",
            "title",
            "author",
            "author_name",
            "genre",
            "description",
            "isbn",
            "published_date",
            "total_copies",
            "available_copies",
        )


class LoanSerializer(serializers.ModelSerializer):
    book_title = serializers.CharField(source="book.title", read_only=True)
    username = serializers.CharField(source="user.username", read_only=True)
    is_returned = serializers.BooleanField(read_only=True)

    class Meta:
        model = Loan
        fields = (
            "id",
            "book",
            "book_title",
            "user",
            "username",
            "issued_at",
            "due_at",
            "returned_at",
            "is_returned",
        )
        read_only_fields = ("issued_at", "returned_at")

        # ВАЖНО: user необязателен в запросе.
        # Для обычного пользователя user выставляется в perform_create(viewset),
        # staff может указать user явно (если захочет).
        extra_kwargs = {
            "user": {"required": False},
        }

    def validate(self, attrs):
        book = attrs.get("book")
        if book and book.available_copies < 1:
            raise serializers.ValidationError("Нет доступных экземпляров для выдачи.")
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        book = validated_data["book"]
        book.available_copies -= 1
        book.save(update_fields=["available_copies"])
        return super().create(validated_data)


class ReturnLoanSerializer(serializers.Serializer):
    returned_at = serializers.DateTimeField(required=False)

    @transaction.atomic
    def save(self, loan: Loan):
        if loan.returned_at is not None:
            return loan
        returned_at = self.validated_data.get("returned_at", timezone.now())
        loan.returned_at = returned_at
        loan.save(update_fields=["returned_at"])

        book = loan.book
        book.available_copies += 1
        book.save(update_fields=["available_copies"])
        return loan
