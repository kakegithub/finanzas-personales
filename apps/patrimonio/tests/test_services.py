"""Pruebas de la lógica de negocio de patrimonio."""

from datetime import date
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied

from apps.patrimonio.models import Activo, HistorialValor, TipoActivo
from apps.patrimonio.services import (
    actualizar_todos_los_valores,
    actualizar_valor_activo,
    evolucion_patrimonio,
    ganancia_por_activo,
    total_patrimonio,
)

Usuario = get_user_model()


@pytest.fixture
def usuario(db):
    return Usuario.objects.create_user(
        username="patrimonio",
        email="patrimonio@example.com",
        password="ClaveSegura123!",
    )


@pytest.fixture
def otro_usuario(db):
    return Usuario.objects.create_user(
        username="otro-patrimonio",
        email="otro-patrimonio@example.com",
        password="ClaveSegura123!",
    )


def crear_activo(usuario, tipo, nombre, actual, invertido=None, activo=True):
    return Activo.objects.create(
        usuario=usuario,
        tipo=tipo,
        bloque=tipo.bloque,
        nombre=nombre,
        importe_actual=Decimal(actual),
        importe_invertido=Decimal(invertido) if invertido is not None else None,
        activo=activo,
    )


def test_total_patrimonio_desglosa_bloques_y_excluye_archivados(usuario):
    cuenta = TipoActivo.objects.create(
        usuario=usuario, nombre="Cuenta", bloque=TipoActivo.Bloque.EFECTIVO
    )
    bolsa = TipoActivo.objects.create(
        usuario=usuario, nombre="Bolsa", bloque=TipoActivo.Bloque.INVERSION
    )
    crear_activo(usuario, cuenta, "Cajamar", "1000.00")
    crear_activo(usuario, bolsa, "ETF", "500.00")
    crear_activo(usuario, cuenta, "Cuenta antigua", "9999.00", activo=False)

    resultado = total_patrimonio(usuario)

    assert resultado["efectivo"] == Decimal("1000.00")
    assert resultado["inversiones"] == Decimal("500.00")
    assert resultado["total"] == Decimal("1500.00")


def test_total_patrimonio_aisla_usuarios(usuario, otro_usuario):
    cuenta = TipoActivo.objects.create(
        usuario=usuario, nombre="Cuenta", bloque=TipoActivo.Bloque.EFECTIVO
    )
    crear_activo(usuario, cuenta, "Mía", "100.00")
    crear_activo(otro_usuario, cuenta, "No debería ser posible editarla", "900.00")

    assert total_patrimonio(usuario)["total"] == Decimal("100.00")


def test_ganancia_por_activo_calcula_euros_y_porcentaje(usuario):
    bolsa = TipoActivo.objects.create(
        usuario=usuario, nombre="Bolsa", bloque=TipoActivo.Bloque.INVERSION
    )
    activo = crear_activo(usuario, bolsa, "ETF", "1250.00", invertido="1000.00")

    ganancia = ganancia_por_activo(activo)

    assert ganancia is not None
    assert ganancia["eur"] == Decimal("250.00")
    assert ganancia["porcentaje"] == Decimal("25.00")


def test_ganancia_por_activo_sin_invertido_o_invertido_cero(usuario):
    bolsa = TipoActivo.objects.create(
        usuario=usuario, nombre="Bolsa", bloque=TipoActivo.Bloque.INVERSION
    )
    sin_invertido = crear_activo(usuario, bolsa, "Bitcoin", "100.00")
    invertido_cero = crear_activo(usuario, bolsa, "Oro", "100.00", invertido="0.00")

    assert ganancia_por_activo(sin_invertido) is None
    assert ganancia_por_activo(invertido_cero) == {
        "eur": Decimal("100.00"),
        "porcentaje": None,
    }


def test_cada_actualizacion_crea_historial_incluso_en_la_misma_fecha(usuario):
    cuenta = TipoActivo.objects.create(
        usuario=usuario, nombre="Cuenta", bloque=TipoActivo.Bloque.EFECTIVO
    )
    activo = crear_activo(usuario, cuenta, "Cajamar", "0.00")

    actualizar_valor_activo(activo, Decimal("100.005"), usuario=usuario)
    actualizar_valor_activo(activo, Decimal("125.50"), usuario=usuario)

    activo.refresh_from_db()
    assert activo.importe_actual == Decimal("125.50")
    assert list(activo.historial.values_list("valor", flat=True)) == [
        Decimal("125.50"),
        Decimal("100.01"),
    ]


def test_actualizar_valor_rechaza_un_usuario_que_no_es_propietario(usuario, otro_usuario):
    cuenta = TipoActivo.objects.create(
        usuario=usuario, nombre="Cuenta", bloque=TipoActivo.Bloque.EFECTIVO
    )
    activo = crear_activo(usuario, cuenta, "Cajamar", "0.00")

    with pytest.raises(PermissionDenied):
        actualizar_valor_activo(activo, Decimal("100.00"), usuario=otro_usuario)


def test_actualizacion_multiple_ignora_activos_ajenos_y_valores_sin_cambios(usuario, otro_usuario):
    cuenta = TipoActivo.objects.create(
        usuario=usuario, nombre="Cuenta", bloque=TipoActivo.Bloque.EFECTIVO
    )
    propio = crear_activo(usuario, cuenta, "Propio", "10.00")
    ajeno = crear_activo(otro_usuario, cuenta, "Ajeno", "20.00")

    creados = actualizar_todos_los_valores(
        usuario,
        {propio.pk: Decimal("10.00"), ajeno.pk: Decimal("999.00")},
    )

    assert creados == []
    ajeno.refresh_from_db()
    assert ajeno.importe_actual == Decimal("20.00")
    assert HistorialValor.objects.count() == 0


def test_evolucion_conserva_el_ultimo_valor_de_cada_activo(usuario):
    cuenta = TipoActivo.objects.create(
        usuario=usuario, nombre="Cuenta", bloque=TipoActivo.Bloque.EFECTIVO
    )
    bolsa = TipoActivo.objects.create(
        usuario=usuario, nombre="Bolsa", bloque=TipoActivo.Bloque.INVERSION
    )
    cajamar = crear_activo(usuario, cuenta, "Cajamar", "150.00")
    etf = crear_activo(usuario, bolsa, "ETF", "200.00")
    HistorialValor.objects.create(activo=cajamar, fecha=date(2026, 1, 1), valor=Decimal("100.00"))
    HistorialValor.objects.create(activo=cajamar, fecha=date(2026, 1, 3), valor=Decimal("150.00"))
    HistorialValor.objects.create(activo=etf, fecha=date(2026, 1, 2), valor=Decimal("200.00"))

    evolucion = evolucion_patrimonio(usuario)

    assert evolucion["labels"] == ["01/01/2026", "02/01/2026", "03/01/2026"]
    assert evolucion["valores"] == [Decimal("100.00"), Decimal("300.00"), Decimal("350.00")]

    solo_inversiones = evolucion_patrimonio(usuario, solo_inversiones=True)
    assert solo_inversiones["valores"] == [Decimal("0.00"), Decimal("200.00"), Decimal("200.00")]


def test_actualizar_precios_sigue_siendo_manual_y_no_modifica_valores(usuario):
    cuenta = TipoActivo.objects.create(
        usuario=usuario, nombre="Cuenta", bloque=TipoActivo.Bloque.EFECTIVO
    )
    activo = crear_activo(usuario, cuenta, "Cajamar", "100.00")

    from apps.patrimonio.services import actualizar_precios_activos

    resultado = actualizar_precios_activos(usuario)

    activo.refresh_from_db()
    assert resultado["actualizados"] == 0
    assert activo.importe_actual == Decimal("100.00")
