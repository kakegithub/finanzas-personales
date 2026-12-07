"""Pruebas del registro de módulos y del dashboard global."""

from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from apps.core.modules import get_finance_modules
from apps.core.services import obtener_ajustes

Usuario = get_user_model()


@pytest.fixture
def usuario(db):
    return Usuario.objects.create_user(
        username="ana",
        email="ana@example.com",
        password="ClaveSegura123!",
        first_name="Ana",
    )


def test_modulos_registrados_en_orden():
    modulos = get_finance_modules()
    etiquetas = [modulo.module_label for modulo in modulos]
    assert etiquetas[0] == "Panel"
    assert "Ingresos" in etiquetas

    ordenes = [modulo.module_order for modulo in modulos]
    assert ordenes == sorted(ordenes)


def test_cada_modulo_genera_su_elemento_de_navegacion():
    items = [modulo.get_nav_item() for modulo in get_finance_modules()]
    assert all(item is not None for item in items)
    destinos = {item.label: item.url for item in items}
    assert destinos["Panel"] == reverse("core:dashboard")
    assert destinos["Ingresos"] == reverse("ingresos:dashboard")


def test_obtener_ajustes_crea_el_registro_una_sola_vez(usuario):
    ajustes = obtener_ajustes(usuario)
    assert ajustes.porcentaje_reserva == 10
    assert obtener_ajustes(usuario).pk == ajustes.pk


def test_dashboard_requiere_autenticacion(client):
    response = client.get(reverse("core:dashboard"))
    assert response.status_code == 302
    assert reverse("accounts:login") in response.headers["Location"]


def test_dashboard_muestra_los_modulos(client, usuario):
    client.force_login(usuario)
    response = client.get(reverse("core:dashboard"))
    assert response.status_code == 200
    assert "Ingresos" in response.content.decode()
    assert "Reserva automática" in response.content.decode()


def test_ajustes_permite_cambiar_el_porcentaje(client, usuario):
    client.force_login(usuario)
    response = client.post(reverse("core:ajustes"), {"porcentaje_reserva": "15,5"})
    assert response.status_code == 302
    assert obtener_ajustes(usuario).porcentaje_reserva == Decimal("15.50")


def test_ajustes_rechaza_porcentajes_fuera_de_rango(client, usuario):
    client.force_login(usuario)
    response = client.post(reverse("core:ajustes"), {"porcentaje_reserva": "150"})
    assert response.status_code == 200
    assert "porcentaje_reserva" in response.context["form"].errors
    assert obtener_ajustes(usuario).porcentaje_reserva == 10
