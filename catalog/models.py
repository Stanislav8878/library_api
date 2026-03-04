"""Database models for the library domain.

Entities:
- Author: book author.
- Book: library book with copy counters (total/available).
- Loan: a book issue to a user, with optional due date and return timestamp.
"""
from django.conf import settings
from django.db import models
from django.utils import timezone


class Author(models.Model):
    """Book author."""

    full_name = models.CharField(max_length=255)
    birth_date = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["full_name"]

    def __str__(self) -> str:
        """Human-readable representation for admin/UI."""
        return self.full_name


class Book(models.Model):
    """Library book with counters for total/available copies."""

    title = models.CharField(max_length=255)
    author = models.ForeignKey(Author, on_delete=models.PROTECT, related_name="books")
    genre = models.CharField(max_length=100, blank=True, default="")
    description = models.TextField(blank=True, default="")
    isbn = models.CharField(max_length=32, unique=True)
    published_date = models.DateField(null=True, blank=True)

    total_copies = models.PositiveIntegerField(default=1)
    available_copies = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ["title"]
        indexes = [
            models.Index(fields=["title"]),
            models.Index(fields=["genre"]),
            models.Index(fields=["isbn"]),
        ]

    def __str__(self) -> str:
        """Human-readable representation for admin/UI."""
        return f"{self.title} ({self.author})"


class Loan(models.Model):
    """A record of a book being issued to a user."""

    book = models.ForeignKey(Book, on_delete=models.PROTECT, related_name="loans")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="loans"
    )

    issued_at = models.DateTimeField(default=timezone.now)
    due_at = models.DateTimeField(null=True, blank=True)
    returned_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-issued_at"]
        indexes = [
            models.Index(fields=["returned_at"]),
            models.Index(fields=["issued_at"]),
        ]

    @property
    def is_returned(self) -> bool:
        """Return True if the loan has been returned."""
        return self.returned_at is not None
