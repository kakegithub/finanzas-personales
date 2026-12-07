"""Pruebas de la lógica de negocio del módulo de gastos."""

from datetime import date
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model

from apps.gastos.models import CategoriaGasto, GastoFijo, GastoFijoMensual, GastoOpcional
from apps.gastos.services import (
    CATEGORIAS_POR_DEFECTO,
    anios_disponibles,
    asegurar_gastos_fijos_del_mes,
    categorias_de_usuario,
    confirmar_registro_fijo,
    evolucion_gasto_fijo,
    evolucion_mensual,
    filtrar_gastos_opcionales,
    movimientos_del_periodo,
    reparto_por_categoria,
    resumen_financiero_mensual,
    resumen_mensual,
    total_de_gastos_opcionales,
)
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
def categoria(usuario):
    return CategoriaGasto.objects.create(
        usuario=usuario,
        nombre="Vivienda",
        color=CategoriaGasto.Color.EMERALD,
    )


def crear_fijo(usuario, categoria, *, nombre="Alquiler", estimado="750.00", activo=True):
    return GastoFijo.objects.create(
        usuario=usuario,
        nombre=nombre,
        categoria=categoria,
        importe_estimado=Decimal(estimado) if estimado is not None else None,
        activo=activo,
    )


def crear_opcional(usuario, categoria, importe="50.00", fecha=None, concepto="Compra"):
    return GastoOpcional.objects.create(
        usuario=usuario,
        fecha=fecha or date(2026, 1, 15),
        concepto=concepto,
        importe=Decimal(importe),
        categoria=categoria,
    )


def test_categorias_por_defecto_son_idempotentes(usuario):
    categorias = list(categorias_de_usuario(usuario))

    assert len(categorias) == len(CATEGORIAS_POR_DEFECTO)
    assert [categoria.nombre for categoria in categorias][:2] == ["Vivienda", "Comunicaciones"]

    otra_vez = list(categorias_de_usuario(usuario))
    assert len(otra_vez) == len(categorias)
    assert CategoriaGasto.objects.filter(usuario=usuario).count() == len(categorias)


def test_categorias_por_defecto_no_tocan_las_del_usuario(usuario):
    CategoriaGasto.objects.create(usuario=usuario, nombre="Mascotas")

    categorias = list(categorias_de_usuario(usuario))

    assert [categoria.nombre for categoria in categorias] == ["Mascotas"]


def test_genera_registros_pendientes_solo_de_plantillas_activas(usuario, categoria):
    activa = crear_fijo(usuario, categoria, nombre="Alquiler", estimado="750.00")
    crear_fijo(usuario, categoria, nombre="Antiguo", estimado="50.00", activo=False)

    creados = asegurar_gastos_fijos_del_mes(usuario, 2026, 1)

    assert len(creados) == 1
    registro = GastoFijoMensual.objects.get(gasto_fijo=activa)
    assert registro.importe == Decimal("750.00")
    assert registro.confirmado is False
    assert not GastoFijoMensual.objects.filter(gasto_fijo__nombre="Antiguo").exists()


def test_generar_es_idempotente_y_respeta_el_importe_ajustado(usuario, categoria):
    crear_fijo(usuario, categoria)

    primera = asegurar_gastos_fijos_del_mes(usuario, 2026, 1)
    registro = primera[0]
    registro.importe = Decimal("780.00")
    registro.save(update_fields=["importe"])

    segunda = asegurar_gastos_fijos_del_mes(usuario, 2026, 1)

    assert segunda == []
    registro.refresh_from_db()
    assert registro.importe == Decimal("780.00")


def test_el_mes_siguiente_hereda_el_importe_real_del_anterior(usuario, categoria):
    crear_fijo(usuario, categoria, estimado="750.00")
    enero = asegurar_gastos_fijos_del_mes(usuario, 2026, 1)[0]
    confirmar_registro_fijo(enero, Decimal("812.45"))

    febrero = asegurar_gastos_fijos_del_mes(usuario, 2026, 2)[0]

    assert febrero.importe == Decimal("812.45")
    assert febrero.confirmado is False


def test_confirmar_registro_cambia_importe_y_estado(usuario, categoria):
    crear_fijo(usuario, categoria)
    registro = asegurar_gastos_fijos_del_mes(usuario, 2026, 1)[0]

    confirmar_registro_fijo(registro, Decimal("799.99"))

    registro.refresh_from_db()
    assert registro.importe == Decimal("799.99")
    assert registro.confirmado is True


def test_resumen_mensual_suma_fijos_y_opcionales(usuario, otro_usuario, categoria):
    crear_fijo(usuario, categoria, estimado="750.00")
    crear_opcional(usuario, categoria, "50.00")
    crear_opcional(usuario, categoria, "25.25", concepto="Cine")
    crear_opcional(otro_usuario, categoria, "999.00", concepto="Ajeno")

    resumen = resumen_mensual(usuario, 2026, 1)

    assert resumen.total_fijos == Decimal("750.00")
    assert resumen.total_opcionales == Decimal("75.25")
    assert resumen.total == Decimal("825.25")
    assert resumen.numero_fijos == 1
    assert resumen.numero_opcionales == 2
    assert resumen.pendientes == 1
    assert resumen.confirmados == 0


def test_reparto_por_categoria_mezcla_fijos_y_opcionales(usuario, categoria):
    otra = CategoriaGasto.objects.create(usuario=usuario, nombre="Ocio")
    crear_fijo(usuario, categoria, estimado="750.00")
    asegurar_gastos_fijos_del_mes(usuario, 2026, 1)
    crear_opcional(usuario, categoria, "50.00")
    crear_opcional(usuario, otra, "30.00")

    reparto = reparto_por_categoria(usuario, 2026, 1)

    assert [(item.nombre, item.total) for item in reparto] == [
        ("Vivienda", Decimal("800.00")),
        ("Ocio", Decimal("30.00")),
    ]
    assert reparto[0].color_hex == "#10b981"


def test_evolucion_mensual_devuelve_doce_puntos(usuario, categoria):
    crear_fijo(usuario, categoria, estimado="750.00")
    crear_opcional(usuario, categoria, "50.00", date(2026, 1, 10))
    asegurar_gastos_fijos_del_mes(usuario, 2026, 1)

    puntos = evolucion_mensual(usuario, 2026)

    assert len(puntos) == 12
    assert puntos[0].etiqueta == "Ene"
    assert puntos[0].fijos == Decimal("750.00")
    assert puntos[0].opcionales == Decimal("50.00")
    assert puntos[0].total == Decimal("800.00")
    assert puntos[1].total == Decimal("0.00")


def test_evolucion_de_un_gasto_fijo_con_importes_distintos(usuario, categoria):
    fijo = crear_fijo(usuario, categoria)
    GastoFijoMensual.objects.create(
        gasto_fijo=fijo,
        anio=2026,
        mes=1,
        importe=Decimal("750.00"),
        confirmado=True,
    )
    GastoFijoMensual.objects.create(
        gasto_fijo=fijo,
        anio=2026,
        mes=2,
        importe=Decimal("812.45"),
        confirmado=True,
    )
    GastoFijoMensual.objects.create(
        gasto_fijo=fijo,
        anio=2026,
        mes=3,
        importe=Decimal("900.00"),
        confirmado=False,
    )

    evolucion = evolucion_gasto_fijo(fijo)

    assert [punto.importe for punto in evolucion.puntos] == [
        Decimal("750.00"),
        Decimal("812.45"),
        Decimal("900.00"),
    ]
    assert evolucion.puntos[0].etiqueta == "Ene 2026"
    assert evolucion.total == Decimal("2462.45")
    # La media usa solo los meses confirmados.
    assert evolucion.media == Decimal("781.23")


def test_movimientos_unificados_y_filtros(usuario, otro_usuario, categoria):
    otro = CategoriaGasto.objects.create(usuario=usuario, nombre="Ocio")
    fijo = crear_fijo(usuario, categoria, estimado="750.00")
    asegurar_gastos_fijos_del_mes(usuario, 2026, 1)
    crear_opcional(usuario, otro, "30.00", date(2026, 1, 20), "Cine")
    crear_opcional(otro_usuario, categoria, "999.00", date(2026, 1, 20), "Ajeno")

    todos = movimientos_del_periodo(usuario, anio=2026, mes=1)
    assert {movimiento.tipo for movimiento in todos} == {"fijo", "opcional"}
    assert len(todos) == 2

    solo_fijos = movimientos_del_periodo(usuario, anio=2026, mes=1, tipo="fijo")
    assert len(solo_fijos) == 1
    assert solo_fijos[0].pk == GastoFijoMensual.objects.get(gasto_fijo=fijo).pk

    solo_ocio = movimientos_del_periodo(usuario, anio=2026, mes=1, categoria_id=otro.pk)
    assert len(solo_ocio) == 1
    assert solo_ocio[0].concepto == "Cine"


def test_filtros_y_anios_disponibles(usuario, categoria):
    crear_opcional(usuario, categoria, "10.00", date(2024, 5, 1))
    crear_opcional(usuario, categoria, "20.00", date(2026, 1, 1))
    crear_opcional(usuario, categoria, "30.00", date(2026, 1, 2))

    enero = filtrar_gastos_opcionales(usuario, anio=2026, mes=1)
    assert total_de_gastos_opcionales(enero) == Decimal("50.00")
    assert enero.count() == 2
    assert anios_disponibles(usuario) == [2026, 2024]


def test_resumen_financiero_integra_ingresos_y_gastos(usuario, categoria):
    Ingreso.objects.create(
        usuario=usuario,
        fecha=date(2026, 1, 10),
        concepto="Nómina",
        importe=Decimal("1000.00"),
        categoria=Ingreso.Categoria.NOMINA,
    )
    crear_fijo(usuario, categoria, estimado="750.00")
    crear_opcional(usuario, categoria, "50.00")

    resumen = resumen_financiero_mensual(usuario, 2026, 1)

    assert resumen.ingresos_total == Decimal("1000.00")
    assert resumen.reserva == Decimal("100.00")
    assert resumen.disponible_ingresos == Decimal("900.00")
    assert resumen.gastos_fijos == Decimal("750.00")
    assert resumen.gastos_opcionales == Decimal("50.00")
    assert resumen.gastos_total == Decimal("800.00")
    assert resumen.libre == Decimal("100.00")
    assert resumen.porcentaje == Decimal("10.00")
