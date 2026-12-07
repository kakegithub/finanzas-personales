"""Pruebas de las vistas del módulo de ingresos."""

from datetime import date
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone

from apps.ingresos.models import Ingreso

Usuario = get_user_model()


@pytest.fixture
def usuario(db):
    return Usuario.objects.create_user(
        username="ana",
        email="ana@example.com",
        password="ClaveSegura123!",
    )


@pytest.fixture
def otro_usuario(db):
    return Usuario.objects.create_user(
        username="bruno",
        email="bruno@example.com",
        password="ClaveSegura123!",
    )


@pytest.fixture
def cliente(usuario, client):
    client.force_login(usuario)
    return client


def crear_ingreso(usuario, importe="100.00", fecha=None, concepto="Nómina"):
    return Ingreso.objects.create(
        usuario=usuario,
        fecha=fecha or timezone.localdate(),
        concepto=concepto,
        importe=Decimal(importe),
    )


def test_todas_las_vistas_requieren_autenticacion(client):
    rutas = [
        reverse("ingresos:dashboard"),
        reverse("ingresos:lista"),
        reverse("ingresos:crear"),
    ]
    for ruta in rutas:
        response = client.get(ruta)
        assert response.status_code == 302
        assert reverse("accounts:login") in response.headers["Location"]


def test_dashboard_muestra_tarjetas_y_grafico(cliente, usuario):
    crear_ingreso(usuario, "2450.00")
    response = cliente.get(reverse("ingresos:dashboard"))

    assert response.status_code == 200
    assert len(response.context["tarjetas"]) == 4
    assert len(response.context["datos_grafico"]["labels"]) == 12
    assert "grafico-evolucion" in response.content.decode()
    assert 'id="datos-grafico"' in response.content.decode()


def test_dashboard_aisla_los_datos_por_usuario(cliente, usuario, otro_usuario):
    crear_ingreso(usuario, "100.00")
    crear_ingreso(otro_usuario, "999.00")

    response = cliente.get(reverse("ingresos:dashboard"))
    total = response.context["tarjetas"][0].value
    assert "100,00 €" in total
    assert "999" not in total


def test_listado_filtra_por_mes(cliente, usuario):
    crear_ingreso(usuario, "100.00", date(2026, 1, 5), "Enero")
    crear_ingreso(usuario, "200.00", date(2026, 2, 5), "Febrero")

    response = cliente.get(reverse("ingresos:lista"), {"anio": 2026, "mes": 1})
    assert response.status_code == 200
    assert response.context["desglose"].total == Decimal("100.00")
    conceptos = [ingreso.concepto for ingreso in response.context["ingresos"]]
    assert conceptos == ["Enero"]


def test_listado_filtra_por_categoria_invalida_sin_romper(cliente, usuario):
    crear_ingreso(usuario, "100.00")
    response = cliente.get(reverse("ingresos:lista"), {"categoria": "no-existe"})
    assert response.status_code == 200
    assert response.context["filtros"]["categoria"] is None


def test_crear_ingreso_asigna_el_usuario(cliente, usuario):
    response = cliente.post(
        reverse("ingresos:crear"),
        {
            "fecha": "2026-06-15",
            "concepto": "Proyecto web",
            "importe": "1.234,56",
            "categoria": "freelance",
            "notas": "Cliente de ejemplo",
        },
    )
    assert response.status_code == 302
    ingreso = Ingreso.objects.get(concepto="Proyecto web")
    assert ingreso.usuario == usuario
    assert ingreso.importe == Decimal("1234.56")


def test_crear_ingreso_con_importe_cero(cliente, usuario):
    response = cliente.post(
        reverse("ingresos:crear"),
        {
            "fecha": "2026-06-15",
            "concepto": "Ingreso pendiente",
            "importe": "0,00",
            "categoria": "nomina",
            "notas": "",
        },
    )
    assert response.status_code == 302
    ingreso = Ingreso.objects.get(concepto="Ingreso pendiente")
    assert ingreso.usuario == usuario
    assert ingreso.importe == Decimal("0.00")


def test_crear_ingreso_con_datos_invalidos_no_guarda(cliente):
    response = cliente.post(
        reverse("ingresos:crear"),
        {"fecha": "2026-06-15", "concepto": "", "importe": "-5", "categoria": "nomina"},
    )
    assert response.status_code == 200
    assert not Ingreso.objects.exists()


def test_no_se_puede_editar_un_ingreso_ajeno(cliente, otro_usuario):
    ajeno = crear_ingreso(otro_usuario)
    response = cliente.get(reverse("ingresos:editar", args=[ajeno.pk]))
    assert response.status_code == 404


def test_no_se_puede_eliminar_un_ingreso_ajeno(cliente, otro_usuario):
    ajeno = crear_ingreso(otro_usuario)
    response = cliente.post(reverse("ingresos:eliminar", args=[ajeno.pk]))
    assert response.status_code == 404
    assert Ingreso.objects.filter(pk=ajeno.pk).exists()


def test_editar_ingreso_propio(cliente, usuario):
    ingreso = crear_ingreso(usuario, "100.00")

    response = cliente.post(
        reverse("ingresos:editar", args=[ingreso.pk]),
        {
            "fecha": "2026-06-15",
            "concepto": "Concepto actualizado",
            "importe": "250,75",
            "categoria": "extra",
            "notas": "",
        },
    )

    assert response.status_code == 302
    ingreso.refresh_from_db()
    assert ingreso.concepto == "Concepto actualizado"
    assert ingreso.importe == Decimal("250.75")
    assert ingreso.usuario == usuario


def test_eliminar_ingreso_propio(cliente, usuario):
    ingreso = crear_ingreso(usuario)

    response = cliente.post(reverse("ingresos:eliminar", args=[ingreso.pk]))

    assert response.status_code == 302
    assert not Ingreso.objects.filter(pk=ingreso.pk).exists()


def test_formulario_muestra_la_vista_previa_de_reserva(cliente):
    response = cliente.get(reverse("ingresos:crear"))
    contenido = response.content.decode()
    assert "data-preview-reserva" in contenido
    assert "Reserva automática" in contenido
