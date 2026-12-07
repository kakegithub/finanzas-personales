"""Pruebas de la lógica de negocio del módulo de ingresos."""

from datetime import date
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model

from apps.core.services import obtener_ajustes
from apps.ingresos.models import Ingreso
from apps.ingresos.services import (
    anios_disponibles,
    calcular_desglose,
    calcular_disponible,
    calcular_reserva,
    desglose_de_queryset,
    evolucion_mensual,
    filtrar_ingresos,
    ingresos_de_usuario,
    resumen_anual,
    resumen_mensual,
)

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


def crear_ingreso(usuario, importe, fecha=None, concepto="Ingreso", categoria="nomina"):
    return Ingreso.objects.create(
        usuario=usuario,
        fecha=fecha or date(2026, 6, 15),
        concepto=concepto,
        importe=Decimal(importe),
        categoria=categoria,
    )


def test_calcular_reserva_redondea_a_dos_decimales():
    assert calcular_reserva(Decimal("100.05"), Decimal("10")) == Decimal("10.01")
    assert calcular_reserva(Decimal("2450.00"), Decimal("10")) == Decimal("245.00")
    assert calcular_reserva(Decimal("10.00"), Decimal("7.5")) == Decimal("0.75")


def test_calcular_disponible_descuenta_la_reserva():
    assert calcular_disponible(Decimal("100.05"), Decimal("10")) == Decimal("90.04")


def test_calcular_desglose_suma_reservas_redondeadas():
    importes = [Decimal("100.05"), Decimal("100.05")]
    desglose = calcular_desglose(importes, Decimal("10"))

    assert desglose.total == Decimal("200.10")
    # 10.005 se redondea a 10.01 en cada ingreso: 20.02, no 20.01.
    assert desglose.reserva == Decimal("20.02")
    assert desglose.disponible == Decimal("180.08")
    assert desglose.numero_ingresos == 2


def test_calcular_desglose_vacio():
    desglose = calcular_desglose([], Decimal("10"))
    assert desglose.total == Decimal("0.00")
    assert desglose.reserva == Decimal("0.00")
    assert desglose.disponible == Decimal("0.00")
    assert desglose.numero_ingresos == 0


def test_ingresos_de_usuario_aisla_los_datos(usuario, otro_usuario):
    crear_ingreso(usuario, "100.00")
    crear_ingreso(otro_usuario, "999.00")

    propios = ingresos_de_usuario(usuario)
    assert propios.count() == 1
    assert propios.first().importe == Decimal("100.00")


def test_resumen_mensual_y_anual(usuario, otro_usuario):
    crear_ingreso(usuario, "1000.00", date(2026, 1, 10))
    crear_ingreso(usuario, "500.00", date(2026, 1, 20))
    crear_ingreso(usuario, "300.00", date(2026, 2, 5))
    crear_ingreso(otro_usuario, "8000.00", date(2026, 1, 15))

    enero = resumen_mensual(usuario, 2026, 1)
    assert enero.total == Decimal("1500.00")
    assert enero.reserva == Decimal("150.00")
    assert enero.disponible == Decimal("1350.00")
    assert enero.numero_ingresos == 2

    anual = resumen_anual(usuario, 2026)
    assert anual.total == Decimal("1800.00")
    assert anual.reserva == Decimal("180.00")


def test_resumen_usa_el_porcentaje_configurado(usuario):
    crear_ingreso(usuario, "200.00", date(2026, 3, 1))
    ajustes = obtener_ajustes(usuario)
    ajustes.porcentaje_reserva = Decimal("25.00")
    ajustes.save()

    resumen = resumen_mensual(usuario, 2026, 3)
    assert resumen.reserva == Decimal("50.00")
    assert resumen.disponible == Decimal("150.00")


def test_evolucion_mensual_devuelve_doce_puntos(usuario):
    crear_ingreso(usuario, "1000.00", date(2026, 1, 10))
    crear_ingreso(usuario, "500.00", date(2026, 7, 10))

    puntos = evolucion_mensual(usuario, 2026)
    assert len(puntos) == 12
    assert puntos[0].etiqueta == "Ene"
    assert puntos[0].total == Decimal("1000.00")
    assert puntos[0].reserva == Decimal("100.00")
    assert puntos[6].total == Decimal("500.00")
    assert puntos[1].total == Decimal("0.00")


def test_filtrar_ingresos_por_periodo_y_categoria(usuario):
    crear_ingreso(usuario, "100.00", date(2026, 1, 5), categoria="nomina")
    crear_ingreso(usuario, "200.00", date(2026, 1, 6), categoria="freelance")
    crear_ingreso(usuario, "300.00", date(2026, 2, 7), categoria="nomina")

    assert filtrar_ingresos(usuario, anio=2026, mes=1).count() == 2
    assert filtrar_ingresos(usuario, anio=2026, mes=1, categoria="nomina").count() == 1
    assert filtrar_ingresos(usuario, anio=2026).count() == 3
    assert filtrar_ingresos(usuario, categoria="inventada").count() == 3


def test_desglose_de_queryset(usuario):
    crear_ingreso(usuario, "10.00", date(2026, 1, 1))
    crear_ingreso(usuario, "20.00", date(2026, 1, 2))

    desglose = desglose_de_queryset(filtrar_ingresos(usuario, anio=2026), Decimal("10"))
    assert desglose.total == Decimal("30.00")
    assert desglose.reserva == Decimal("3.00")


def test_anios_disponibles_ordenados(usuario):
    crear_ingreso(usuario, "10.00", date(2024, 1, 1))
    crear_ingreso(usuario, "10.00", date(2026, 1, 1))
    crear_ingreso(usuario, "10.00", date(2025, 1, 1))

    assert anios_disponibles(usuario) == [2026, 2025, 2024]
