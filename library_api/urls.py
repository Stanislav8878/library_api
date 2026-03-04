"""Project URL configuration.

Exposes:
- Admin panel
- OpenAPI schema + Swagger/Redoc UIs (drf-spectacular)
- Auth endpoints (JWT + register/me)
- Catalog endpoints (authors/books/loans)
"""
from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)

urlpatterns = [
    # Redirect from / to Swagger UI
    path("", RedirectView.as_view(url="/api/docs/", permanent=False)),
    path("admin/", admin.site.urls),
    # OpenAPI
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
    # Apps
    path("api/auth/", include("users.urls")),
    path("api/", include("catalog.urls")),
]
