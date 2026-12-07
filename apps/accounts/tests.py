"""Pruebas de registro, acceso y cierre de sesión."""

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

Usuario = get_user_model()

pytestmark = pytest.mark.django_db


@pytest.fixture
def usuario(db):
    return Usuario.objects.create_user(
        username="ana",
        email="ana@example.com",
        password="ClaveSegura123!",
    )


def test_registro_crea_usuario_e_inicia_sesion(client):
    response = client.post(
        reverse("accounts:registro"),
        {
            "first_name": "Ana",
            "username": "ana",
            "email": "ANA@Example.com",
            "password1": "ClaveSegura123!",
            "password2": "ClaveSegura123!",
        },
    )

    assert response.status_code == 302
    usuario = Usuario.objects.get(username="ana")
    assert usuario.email == "ana@example.com"
    assert client.session["_auth_user_id"] == str(usuario.pk)


def test_registro_rechaza_email_duplicado(client, usuario):
    response = client.post(
        reverse("accounts:registro"),
        {
            "first_name": "Otra",
            "username": "otra",
            "email": "ANA@example.com",
            "password1": "ClaveSegura123!",
            "password2": "ClaveSegura123!",
        },
    )

    assert response.status_code == 200
    assert "email" in response.context["form"].errors
    assert Usuario.objects.count() == 1


def test_registro_rechaza_contrasenas_distintas(client):
    response = client.post(
        reverse("accounts:registro"),
        {
            "first_name": "Ana",
            "username": "ana",
            "email": "ana@example.com",
            "password1": "ClaveSegura123!",
            "password2": "OtraClave456!",
        },
    )

    assert response.status_code == 200
    assert not Usuario.objects.exists()


def test_login_correcto_redirige_al_dashboard(client, usuario):
    response = client.post(
        reverse("accounts:login"),
        {"username": "ana", "password": "ClaveSegura123!"},
    )

    assert response.status_code == 302
    assert response.headers["Location"] == reverse("core:dashboard")


def test_login_incorrecto_muestra_error(client, usuario):
    response = client.post(
        reverse("accounts:login"),
        {"username": "ana", "password": "incorrecta"},
    )

    assert response.status_code == 200
    assert response.context["form"].non_field_errors()


def test_logout_requiere_post(client, usuario):
    client.force_login(usuario)
    assert client.get(reverse("accounts:logout")).status_code == 405

    response = client.post(reverse("accounts:logout"))

    assert response.status_code == 302
    assert "_auth_user_id" not in client.session


def test_usuario_autenticado_que_entra_en_login_va_al_dashboard(client, usuario):
    client.force_login(usuario)
    response = client.get(reverse("accounts:login"))
    assert response.status_code == 302
    assert response.headers["Location"] == reverse("core:dashboard")
