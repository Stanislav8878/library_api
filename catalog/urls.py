"""Router-based URL configuration for the catalog API."""
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import AuthorViewSet, BookViewSet, LoanViewSet

router = DefaultRouter()
router.register(r"authors", AuthorViewSet, basename="authors")
router.register(r"books", BookViewSet, basename="books")
router.register(r"loans", LoanViewSet, basename="loans")

urlpatterns = [
    path("", include(router.urls)),
]
