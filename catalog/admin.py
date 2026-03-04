from django.contrib import admin
from .models import Author, Book, Loan

@admin.register(Author)
class AuthorAdmin(admin.ModelAdmin):
    list_display = ("id", "full_name", "birth_date")
    search_fields = ("full_name",)

@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "author", "genre", "isbn", "total_copies", "available_copies")
    search_fields = ("title", "isbn", "genre", "author__full_name")
    list_filter = ("genre", "author")

@admin.register(Loan)
class LoanAdmin(admin.ModelAdmin):
    list_display = ("id", "book", "user", "issued_at", "due_at", "returned_at")
    list_filter = ("returned_at",)
    search_fields = ("book__title", "user__username")
