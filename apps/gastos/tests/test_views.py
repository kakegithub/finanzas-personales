"""Pruebas de las vistas del módulo de gastos."""

from datetime import date
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone

from apps.gastos.models import CategoriaGasto, GastoFijo, GastoFijoMensual, GastoOpcional
from apps.gastos.services import asegurar_gastos_fijos_del_mes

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


@pytest.fixture
def categoria(usuario):
    return CategoriaGasto.objects.create(
        usuario=usuario,
        nombre="Vivienda",
        color=CategoriaGasto.Color.EMERALD,
    )


def crear_fijo(usuario, categoria, nombre="Alquiler", estimado="750.00", activo=True):
    return GastoFijo.objects.create(
        usuario=usuario,
        nombre=nombre,
        categoria=categoria,
        importe_estimado=Decimal(estimado),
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


def test_todas_las_vistas_requieren_autenticacion(client):
    rutas = [
        reverse("gastos:dashboard"),
        reverse("gastos:fijos"),
        reverse("gastos:fijo_crear"),
        reverse("gastos:opcionales"),
        reverse("gastos:opcional_crear"),
        reverse("gastos:movimientos"),
        reverse("gastos:categorias"),
        reverse("gastos:categoria_crear"),
    ]
    for ruta in rutas:
        response = client.get(ruta)
        assert response.status_code == 302
        assert reverse("accounts:login") in response.headers["Location"]


def test_dashboard_muestra_tarjetas_y_graficos(cliente, usuario, categoria):
    crear_fijo(usuario, categoria)
    crear_opcional(usuario, categoria)

    response = cliente.get(reverse("gastos:dashboard"), {"anio": 2026, "mes": 1})
    contenido = response.content.decode()

    assert response.status_code == 200
    assert len(response.context["tarjetas"]) == 4
    assert len(response.context["datos_grafico"]["labels"]) == 12
    assert "grafico-gastos-evolucion" in contenido
    assert "grafico-gastos-categorias" in contenido
    assert 'id="datos-gastos-evolucion"' in contenido
    assert GastoFijoMensual.objects.filter(gasto_fijo__usuario=usuario).count() == 1


def test_dashboard_muestra_el_mes_seleccionado(cliente, usuario, categoria):
    crear_fijo(usuario, categoria)
    crear_opcional(usuario, categoria, fecha=date(2026, 2, 10), concepto="Cine")

    response = cliente.get(reverse("gastos:dashboard"), {"anio": 2026, "mes": 2})

    assert response.context["periodo"] == "Febrero 2026"
    assert response.context["resumen"].total_opcionales == Decimal("50.00")
    assert response.context["anio_seleccionado"] == 2026
    assert response.context["mes_seleccionado"] == 2


def test_dashboard_aisla_los_datos_por_usuario(cliente, usuario, otro_usuario, categoria):
    crear_opcional(usuario, categoria, "100.00")
    crear_opcional(otro_usuario, categoria, "999.00")

    response = cliente.get(reverse("gastos:dashboard"), {"anio": 2026, "mes": 1})
    assert response.context["resumen"].total_opcionales == Decimal("100.00")


def test_dashboard_con_parametros_invalidos_usa_el_mes_actual(cliente):
    hoy = timezone.localdate()
    response = cliente.get(reverse("gastos:dashboard"), {"anio": "x", "mes": "99"})

    assert response.status_code == 200
    assert response.context["anio_seleccionado"] == hoy.year
    assert response.context["mes_seleccionado"] == hoy.month


def test_crear_gasto_opcional_asigna_usuario_y_acepta_importe_localizado(cliente, usuario):
    response = cliente.post(
        reverse("gastos:opcional_crear"),
        {
            "fecha": "2026-06-15",
            "concepto": "Cena",
            "importe": "1.234,56",
            "categoria": "",
            "notas": "",
        },
    )
    # La categoría vacía no es válida: comprobamos que no se guarda nada.
    assert response.status_code == 200
    assert not GastoOpcional.objects.filter(concepto="Cena").exists()

    categoria = CategoriaGasto.objects.create(usuario=usuario, nombre="Mascotas")
    response = cliente.post(
        reverse("gastos:opcional_crear"),
        {
            "fecha": "2026-06-15",
            "concepto": "Cena",
            "importe": "1.234,56",
            "categoria": categoria.pk,
            "notas": "Con amigos",
        },
    )

    assert response.status_code == 302
    gasto = GastoOpcional.objects.get(concepto="Cena")
    assert gasto.usuario == usuario
    assert gasto.importe == Decimal("1234.56")


def test_crear_gasto_opcional_con_importe_cero(cliente, usuario, categoria):
    response = cliente.post(
        reverse("gastos:opcional_crear"),
        {
            "fecha": "2026-06-15",
            "concepto": "Pendiente de revisar",
            "importe": "0,00",
            "categoria": categoria.pk,
            "notas": "",
        },
    )

    assert response.status_code == 302
    gasto = GastoOpcional.objects.get(concepto="Pendiente de revisar")
    assert gasto.importe == Decimal("0.00")


def test_crear_gasto_opcional_invalido_no_guarda(cliente, usuario, categoria):
    response = cliente.post(
        reverse("gastos:opcional_crear"),
        {
            "fecha": "2026-06-15",
            "concepto": "",
            "importe": "-5",
            "categoria": categoria.pk,
            "notas": "",
        },
    )

    assert response.status_code == 200
    assert not GastoOpcional.objects.exists()


def test_no_se_puede_editar_ni_eliminar_un_gasto_ajeno(cliente, otro_usuario, categoria):
    ajeno = crear_opcional(otro_usuario, categoria)

    assert cliente.get(reverse("gastos:opcional_editar", args=[ajeno.pk])).status_code == 404
    assert cliente.post(reverse("gastos:opcional_eliminar", args=[ajeno.pk])).status_code == 404
    assert GastoOpcional.objects.filter(pk=ajeno.pk).exists()


def test_editar_y_eliminar_gasto_opcional_propio(cliente, usuario, categoria):
    gasto = crear_opcional(usuario, categoria)

    response = cliente.post(
        reverse("gastos:opcional_editar", args=[gasto.pk]),
        {
            "fecha": "2026-06-15",
            "concepto": "Actualizado",
            "importe": "250,75",
            "categoria": categoria.pk,
            "notas": "",
        },
    )
    assert response.status_code == 302
    gasto.refresh_from_db()
    assert gasto.concepto == "Actualizado"
    assert gasto.importe == Decimal("250.75")

    response = cliente.post(reverse("gastos:opcional_eliminar", args=[gasto.pk]))
    assert response.status_code == 302
    assert not GastoOpcional.objects.filter(pk=gasto.pk).exists()


def test_listado_opcionales_filtra_por_periodo_y_categoria(cliente, usuario, categoria):
    otra = CategoriaGasto.objects.create(usuario=usuario, nombre="Ocio")
    crear_opcional(usuario, categoria, "10.00", date(2026, 1, 5), "Enero")
    crear_opcional(usuario, otra, "20.00", date(2026, 1, 6), "Cine")
    crear_opcional(usuario, categoria, "30.00", date(2026, 2, 7), "Febrero")

    response = cliente.get(
        reverse("gastos:opcionales"),
        {"anio": 2026, "mes": 1, "categoria": otra.pk},
    )

    assert response.status_code == 200
    assert response.context["total_filtrado"] == Decimal("20.00")
    assert response.context["media_filtrada"] == Decimal("20.00")
    assert [gasto.concepto for gasto in response.context["gastos"]] == ["Cine"]


def test_listado_opcionales_ignora_categoria_ajena(cliente, usuario, otro_usuario, categoria):
    crear_opcional(usuario, categoria)
    ajena = CategoriaGasto.objects.create(usuario=otro_usuario, nombre="Ajena")

    response = cliente.get(reverse("gastos:opcionales"), {"categoria": ajena.pk})

    assert response.status_code == 200
    assert response.context["filtros"]["categoria_id"] is None


def test_crear_gasto_fijo(cliente, usuario, categoria):
    response = cliente.post(
        reverse("gastos:fijo_crear"),
        {
            "nombre": "Internet",
            "categoria": categoria.pk,
            "importe_estimado": "42,00",
            "activo": "on",
            "notas": "",
        },
    )

    assert response.status_code == 302
    gasto = GastoFijo.objects.get(nombre="Internet")
    assert gasto.usuario == usuario
    assert gasto.importe_estimado == Decimal("42.00")
    assert gasto.activo is True


def test_crear_gasto_fijo_con_estimado_cero(cliente, usuario, categoria):
    response = cliente.post(
        reverse("gastos:fijo_crear"),
        {
            "nombre": "Pendiente de definir",
            "categoria": categoria.pk,
            "importe_estimado": "0,00",
            "activo": "on",
            "notas": "",
        },
    )

    assert response.status_code == 302
    gasto = GastoFijo.objects.get(nombre="Pendiente de definir")
    assert gasto.importe_estimado == Decimal("0.00")


def test_nombre_de_gasto_fijo_duplicado_no_se_guarda(cliente, usuario, categoria):
    crear_fijo(usuario, categoria, nombre="Internet")

    response = cliente.post(
        reverse("gastos:fijo_crear"),
        {
            "nombre": "internet",
            "categoria": categoria.pk,
            "importe_estimado": "42,00",
            "activo": "on",
            "notas": "",
        },
    )

    assert response.status_code == 200
    assert GastoFijo.objects.filter(usuario=usuario).count() == 1


def test_alternar_gasto_fijo_conserva_el_historico(cliente, usuario, categoria):
    gasto = crear_fijo(usuario, categoria)
    asegurar_gastos_fijos_del_mes(usuario, 2026, 1)

    response = cliente.post(reverse("gastos:fijo_alternar", args=[gasto.pk]))

    assert response.status_code == 302
    gasto.refresh_from_db()
    assert gasto.activo is False
    assert GastoFijoMensual.objects.filter(gasto_fijo=gasto).count() == 1


def test_confirmar_gasto_fijo_del_mes(cliente, usuario, categoria):
    gasto = crear_fijo(usuario, categoria)
    asegurar_gastos_fijos_del_mes(usuario, 2026, 1)
    registro = GastoFijoMensual.objects.get(gasto_fijo=gasto)

    response = cliente.post(
        reverse("gastos:fijo_mensual_confirmar", args=[registro.pk]),
        {"importe": "812,45"},
    )

    assert response.status_code == 302
    registro.refresh_from_db()
    assert registro.importe == Decimal("812.45")
    assert registro.confirmado is True


def test_no_se_puede_confirmar_un_gasto_fijo_ajeno(cliente, otro_usuario, categoria):
    gasto = crear_fijo(otro_usuario, categoria)
    asegurar_gastos_fijos_del_mes(otro_usuario, 2026, 1)
    registro = GastoFijoMensual.objects.get(gasto_fijo=gasto)

    response = cliente.post(
        reverse("gastos:fijo_mensual_confirmar", args=[registro.pk]),
        {"importe": "1,00"},
    )

    assert response.status_code == 404
    registro.refresh_from_db()
    assert registro.confirmado is False


def test_editar_registro_mensual_propio(cliente, usuario, categoria):
    gasto = crear_fijo(usuario, categoria)
    asegurar_gastos_fijos_del_mes(usuario, 2026, 1)
    registro = GastoFijoMensual.objects.get(gasto_fijo=gasto)

    response = cliente.post(
        reverse("gastos:fijo_mensual_editar", args=[registro.pk]),
        {"importe": "799,95", "confirmado": "on", "notas": "Subida"},
    )

    assert response.status_code == 302
    registro.refresh_from_db()
    assert registro.importe == Decimal("799.95")
    assert registro.confirmado is True
    assert registro.notas == "Subida"


def test_detalle_gasto_fijo_muestra_evolucion(cliente, usuario, categoria):
    gasto = crear_fijo(usuario, categoria)
    GastoFijoMensual.objects.create(
        gasto_fijo=gasto,
        anio=2026,
        mes=1,
        importe=Decimal("750.00"),
        confirmado=True,
    )

    response = cliente.get(reverse("gastos:fijo_detalle", args=[gasto.pk]))

    assert response.status_code == 200
    assert response.context["evolucion"].media == Decimal("750.00")
    contenido = response.content.decode()
    assert "grafico-gasto-fijo" in contenido
    assert 'id="datos-gasto-fijo"' in contenido


def test_movimientos_combina_tipos(cliente, usuario, categoria):
    crear_fijo(usuario, categoria)
    crear_opcional(usuario, categoria)
    asegurar_gastos_fijos_del_mes(usuario, 2026, 1)

    response = cliente.get(reverse("gastos:movimientos"), {"anio": 2026, "mes": 1})

    assert response.status_code == 200
    assert response.context["numero_movimientos"] == 2
    assert response.context["total_filtrado"] == Decimal("800.00")
    assert {movimiento.tipo for movimiento in response.context["movimientos"]} == {
        "fijo",
        "opcional",
    }


def test_categorias_se_crean_por_defecto_en_el_listado(cliente, usuario):
    response = cliente.get(reverse("gastos:categorias"))

    assert response.status_code == 200
    assert CategoriaGasto.objects.filter(usuario=usuario).count() >= 8


def test_crear_categoria_y_evitar_duplicados(cliente, usuario):
    response = cliente.post(
        reverse("gastos:categoria_crear"),
        {"nombre": "Mascotas", "color": CategoriaGasto.Color.AMBER},
    )
    assert response.status_code == 302
    assert CategoriaGasto.objects.filter(usuario=usuario, nombre="Mascotas").exists()

    response = cliente.post(
        reverse("gastos:categoria_crear"),
        {"nombre": "mascotas", "color": CategoriaGasto.Color.SKY},
    )
    assert response.status_code == 200
    assert CategoriaGasto.objects.filter(usuario=usuario, nombre__iexact="Mascotas").count() == 1


def test_no_se_puede_borrar_una_categoria_en_uso(cliente, usuario, categoria):
    crear_fijo(usuario, categoria)

    response = cliente.post(reverse("gastos:categoria_eliminar", args=[categoria.pk]))

    assert response.status_code == 302
    assert CategoriaGasto.objects.filter(pk=categoria.pk).exists()


def test_borrar_categoria_sin_uso(cliente, usuario):
    categoria = CategoriaGasto.objects.create(usuario=usuario, nombre="Temporal")

    response = cliente.post(reverse("gastos:categoria_eliminar", args=[categoria.pk]))

    assert response.status_code == 302
    assert not CategoriaGasto.objects.filter(pk=categoria.pk).exists()
