import pytest
from django.contrib.auth.models import User
from rest_framework.test import APIClient

from catalog.models import Author, Book, Loan


@pytest.fixture
def client():
    return APIClient()


@pytest.fixture
def admin_user():
    # staff=True (суперпользователь) — имеет право CRUD в каталоге
    return User.objects.create_superuser("admin", "admin@test.com", "12345678")


@pytest.fixture
def user():
    return User.objects.create_user("user", password="12345678")


@pytest.fixture
def user2():
    return User.objects.create_user("user2", password="12345678")


@pytest.fixture
def auth_client(client, admin_user):
    token = client.post(
        "/api/auth/token/",
        {"username": "admin", "password": "12345678"},
        format="json",
    ).data["access"]
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return client


def _token_for(client: APIClient, username: str, password: str) -> str:
    return client.post(
        "/api/auth/token/",
        {"username": username, "password": password},
        format="json",
    ).data["access"]


@pytest.mark.django_db
def test_create_author(auth_client):
    response = auth_client.post("/api/authors/", {"full_name": "Толстой"}, format="json")
    assert response.status_code == 201
    assert Author.objects.count() == 1


@pytest.mark.django_db
def test_create_book(auth_client):
    author = Author.objects.create(full_name="Толстой")

    response = auth_client.post(
        "/api/books/",
        {
            "title": "Война и мир",
            "author": author.id,
            "isbn": "123456789",
            "total_copies": 3,
            "available_copies": 3,
        },
        format="json",
    )

    assert response.status_code == 201
    assert Book.objects.count() == 1


@pytest.mark.django_db
def test_search_books(auth_client):
    author = Author.objects.create(full_name="Толстой")
    Book.objects.create(
        title="Война и мир",
        author=author,
        isbn="111",
        total_copies=1,
        available_copies=1,
    )

    response = auth_client.get("/api/books/?search=война")
    assert response.status_code == 200


@pytest.mark.django_db
def test_book_filter_available_true_false(auth_client):
    author = Author.objects.create(full_name="Толстой")
    Book.objects.create(title="A", author=author, isbn="a1", total_copies=1, available_copies=1)
    Book.objects.create(title="B", author=author, isbn="b1", total_copies=1, available_copies=0)

    r_true = auth_client.get("/api/books/?available=true")
    assert r_true.status_code == 200
    assert any(item["title"] == "A" for item in r_true.data)
    assert all(item["available_copies"] > 0 for item in r_true.data)

    r_false = auth_client.get("/api/books/?available=false")
    assert r_false.status_code == 200
    assert any(item["title"] == "B" for item in r_false.data)
    assert all(item["available_copies"] == 0 for item in r_false.data)


@pytest.mark.django_db
def test_loan_book(client, user):
    author = Author.objects.create(full_name="Толстой")
    book = Book.objects.create(
        title="Война и мир",
        author=author,
        isbn="222",
        total_copies=2,
        available_copies=2,
    )

    token = _token_for(client, "user", "12345678")
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    response = client.post("/api/loans/", {"book": book.id}, format="json")
    assert response.status_code == 201

    book.refresh_from_db()
    assert book.available_copies == 1


@pytest.mark.django_db
def test_loan_book_no_copies_returns_400(client, user):
    author = Author.objects.create(full_name="Толстой")
    book = Book.objects.create(
        title="Нет экземпляров",
        author=author,
        isbn="no1",
        total_copies=1,
        available_copies=0,
    )

    token = _token_for(client, "user", "12345678")
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    response = client.post("/api/loans/", {"book": book.id}, format="json")
    assert response.status_code == 400


@pytest.mark.django_db
def test_staff_can_create_loan_for_other_user(auth_client, user2):
    author = Author.objects.create(full_name="Толстой")
    book = Book.objects.create(
        title="Для другого",
        author=author,
        isbn="s1",
        total_copies=1,
        available_copies=1,
    )

    # staff указывает user явно
    response = auth_client.post(
        "/api/loans/",
        {"book": book.id, "user": user2.id},
        format="json",
    )
    assert response.status_code == 201
    loan = Loan.objects.get(id=response.data["id"])
    assert loan.user_id == user2.id


@pytest.mark.django_db
def test_user_list_loans_only_own(client, user, user2):
    author = Author.objects.create(full_name="Толстой")
    book1 = Book.objects.create(title="U1", author=author, isbn="u1", total_copies=1, available_copies=1)
    book2 = Book.objects.create(title="U2", author=author, isbn="u2", total_copies=1, available_copies=1)

    # выдаём напрямую в БД, чтобы быстро создать 2 записи
    Loan.objects.create(book=book1, user=user)
    Loan.objects.create(book=book2, user=user2)

    token = _token_for(client, "user", "12345678")
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    r = client.get("/api/loans/")
    assert r.status_code == 200
    # обычный пользователь должен видеть только свои
    assert len(r.data) == 1
    assert r.data[0]["user"] == user.id


@pytest.mark.django_db
def test_return_book(client, user):
    author = Author.objects.create(full_name="Толстой")
    book = Book.objects.create(
        title="Война и мир",
        author=author,
        isbn="333",
        total_copies=2,
        available_copies=2,
    )

    token = _token_for(client, "user", "12345678")
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    loan = client.post("/api/loans/", {"book": book.id}, format="json").data
    loan_id = loan["id"]

    response = client.post(f"/api/loans/{loan_id}/return/", format="json")
    assert response.status_code == 200

    book.refresh_from_db()
    assert book.available_copies == 2


@pytest.mark.django_db
def test_return_book_forbidden_for_other_user(client, user, user2):
    author = Author.objects.create(full_name="Толстой")
    book = Book.objects.create(
        title="Чужая выдача",
        author=author,
        isbn="z1",
        total_copies=1,
        available_copies=1,
    )
    loan = Loan.objects.create(book=book, user=user)

    token = _token_for(client, "user2", "12345678")
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    r = client.post(f"/api/loans/{loan.id}/return/", format="json")
    assert r.status_code == 403


@pytest.mark.django_db
def test_return_is_idempotent_does_not_double_increment(client, user):
    author = Author.objects.create(full_name="Толстой")
    book = Book.objects.create(
        title="Идемпотентность",
        author=author,
        isbn="idem1",
        total_copies=1,
        available_copies=1,
    )

    token = _token_for(client, "user", "12345678")
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    loan_id = client.post("/api/loans/", {"book": book.id}, format="json").data["id"]
    r1 = client.post(f"/api/loans/{loan_id}/return/", format="json")
    assert r1.status_code == 200
    r2 = client.post(f"/api/loans/{loan_id}/return/", format="json")
    assert r2.status_code == 200

    book.refresh_from_db()
    # возврат дважды не должен увеличивать больше 1 раза
    assert book.available_copies == 1


@pytest.mark.django_db
def test_permission_denied_for_user_create_book(client, user):
    token = _token_for(client, "user", "12345678")
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    response = client.post(
        "/api/books/",
        {"title": "test", "isbn": "444", "total_copies": 1, "available_copies": 1},
        format="json",
    )

    assert response.status_code == 403
