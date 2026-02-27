import pytest
from django.contrib.auth.models import User
from rest_framework.test import APIClient


@pytest.fixture
def client():
    return APIClient()


@pytest.mark.django_db
def test_register_user(client):
    response = client.post("/api/auth/register/", {"username": "testuser", "password": "StrongPass123"}, format="json")
    assert response.status_code == 201
    assert User.objects.filter(username="testuser").exists()


@pytest.mark.django_db
def test_register_duplicate_username_returns_400(client):
    User.objects.create_user(username="testuser", password="x")
    r = client.post("/api/auth/register/", {"username": "testuser", "password": "StrongPass123"}, format="json")
    assert r.status_code == 400


@pytest.mark.django_db
def test_get_jwt_token(client):
    User.objects.create_user(username="testuser", password="StrongPass123")

    response = client.post("/api/auth/token/", {"username": "testuser", "password": "StrongPass123"}, format="json")
    assert response.status_code == 200
    assert "access" in response.data


@pytest.mark.django_db
def test_me_requires_auth_401(client):
    r = client.get("/api/auth/me/")
    assert r.status_code == 401


@pytest.mark.django_db
def test_me_endpoint(client):
    User.objects.create_user(username="testuser", password="StrongPass123")

    token = client.post("/api/auth/token/", {"username": "testuser", "password": "StrongPass123"}, format="json").data["access"]
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    response = client.get("/api/auth/me/")
    assert response.status_code == 200
    assert response.data["username"] == "testuser"


@pytest.mark.django_db
def test_users_list_admin_only(client):
    User.objects.create_superuser("admin", "admin@test.com", "12345678")

    token = client.post("/api/auth/token/", {"username": "admin", "password": "12345678"}, format="json").data["access"]
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    response = client.get("/api/auth/users/")
    assert response.status_code == 200


@pytest.mark.django_db
def test_users_list_forbidden_for_non_admin(client):
    User.objects.create_user("u", password="12345678")
    token = client.post("/api/auth/token/", {"username": "u", "password": "12345678"}, format="json").data["access"]
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    r = client.get("/api/auth/users/")
    assert r.status_code == 403
