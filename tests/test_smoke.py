import pytest


@pytest.mark.django_db
def test_login_page_is_public(client):
    response = client.get("/login/")
    assert response.status_code == 200


@pytest.mark.django_db
def test_documents_redirect_anonymous_user(client):
    response = client.get("/documents/")
    assert response.status_code == 302
    assert "/login/" in response.url
