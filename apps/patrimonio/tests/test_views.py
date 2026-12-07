"""Pruebas de integración de las vistas y del registro del módulo."""

from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from apps.core.modules import get_finance_modules
from apps.patrimonio.models import Activo, HistorialValor, TipoActivo

Usuario = get_user_model()


@pytest.fixture
def usuario(db):
    return Usuario.objects.create_user(
        username="vistas-patrimonio",
        email="vistas-patrimonio@example.com",
        password="ClaveSegura123!",
    )


@pytest.fixture
def otro_usuario(db):
    return Usuario.objects.create_user(
        username="ajeno-patrimonio",
        email="ajeno-patrimonio@example.com",
        password="ClaveSegura123!",
    )


@pytest.fixture
def cliente(usuario, client):
    client.force_login(usuario)
    return client


@pytest.fixture
def tipo_cuenta(usuario):
    return TipoActivo.objects.create(
        usuario=usuario,
        nombre="Cuenta bancaria",
        bloque=TipoActivo.Bloque.EFECTIVO,
    )


@pytest.fixture
def tipo_inversion(usuario):
    return TipoActivo.objects.create(
        usuario=usuario,
        nombre="Fondo/ETF",
        bloque=TipoActivo.Bloque.INVERSION,
    )


def crear_activo(usuario, tipo, nombre="Cajamar", valor="0.00", activo=True):
    return Activo.objects.create(
        usuario=usuario,
        tipo=tipo,
        bloque=tipo.bloque,
        nombre=nombre,
        importe_actual=Decimal(valor),
        activo=activo,
    )


def test_menu_lateral_tiene_el_orden_panel_ingresos_gastos_patrimonio():
    modulos = get_finance_modules()

    assert [modulo.module_label for modulo in modulos] == [
        "Panel",
        "Ingresos",
        "Gastos",
        "Patrimonio",
    ]
    assert [modulo.module_order for modulo in modulos] == [0, 10, 20, 30]
    assert modulos[-1].get_nav_item().url == reverse("patrimonio:dashboard")


def test_dashboard_principal_incluye_una_tarjeta_de_patrimonio(cliente, tipo_cuenta, usuario):
    crear_activo(usuario, tipo_cuenta, valor="250.00")

    response = cliente.get(reverse("core:dashboard"))

    assert response.status_code == 200
    assert "Patrimonio total" in response.content.decode()
    assert "250,00" in response.content.decode()


def test_todas_las_rutas_requieren_autenticacion(client):
    rutas = [
        reverse("patrimonio:dashboard"),
        reverse("patrimonio:activos"),
        reverse("patrimonio:activo_crear"),
        reverse("patrimonio:quick_update"),
        reverse("patrimonio:tipos"),
        reverse("patrimonio:tipo_crear"),
    ]

    for ruta in rutas:
        response = client.get(ruta)
        assert response.status_code == 302
        assert reverse("accounts:login") in response.headers["Location"]


def test_dashboard_renderiza_tarjetas_listado_acciones_y_graficos(cliente, tipo_inversion, usuario):
    activo = crear_activo(usuario, tipo_inversion, nombre="ETF global", valor="1200.00")
    activo.importe_invertido = Decimal("1000.00")
    activo.save(update_fields=["importe_invertido"])
    HistorialValor.objects.create(activo=activo, fecha="2026-01-01", valor=Decimal("1200.00"))

    response = cliente.get(reverse("patrimonio:dashboard"))
    contenido = response.content.decode()

    assert response.status_code == 200
    assert len(response.context["tarjetas"]) == 3
    assert "Patrimonio total" in contenido
    assert "Añadir cuenta/activo" in contenido
    assert "Actualizar saldos" in contenido
    assert "grafico-patrimonio-tipos" in contenido
    assert "grafico-patrimonio-cuentas" in contenido
    assert "grafico-patrimonio-evolucion" in contenido
    assert "Editar ETF global" in contenido
    assert "Archivar ETF global" in contenido


def test_dashboard_filtra_tipo_bloque_y_estado(cliente, tipo_cuenta, tipo_inversion, usuario):
    crear_activo(usuario, tipo_cuenta, nombre="Cajamar")
    crear_activo(usuario, tipo_inversion, nombre="ETF")
    crear_activo(usuario, tipo_cuenta, nombre="Antigua", activo=False)

    response = cliente.get(
        reverse("patrimonio:dashboard"),
        {"tipo": str(tipo_cuenta.pk), "activo": "true"},
    )

    assert response.status_code == 200
    assert [a.nombre for a in response.context["activos"]] == ["Cajamar"]

    response = cliente.get(reverse("patrimonio:dashboard"), {"bloque": "inversión"})
    assert [a.nombre for a in response.context["activos"]] == ["ETF"]


def test_crear_activo_asigna_usuario_bloque_e_historia_inicial(cliente, tipo_cuenta, usuario):
    response = cliente.post(
        reverse("patrimonio:activo_crear"),
        {
            "nombre": "Trade Republic",
            "tipo": str(tipo_cuenta.pk),
            "entidad_plataforma": "Trade Republic",
            "notas": "Cuenta principal",
            "activo": "on",
            "importe_actual": "1.234,56",
            "importe_invertido": "",
            "cantidad": "",
        },
    )

    assert response.status_code == 302
    activo = Activo.objects.get(nombre="Trade Republic")
    assert activo.usuario == usuario
    assert activo.bloque == TipoActivo.Bloque.EFECTIVO
    assert activo.importe_actual == Decimal("1234.56")
    assert activo.historial.count() == 1


def test_no_se_puede_usar_un_tipo_de_otro_usuario(cliente, otro_usuario):
    ajeno = TipoActivo.objects.create(
        usuario=otro_usuario,
        nombre="Tipo ajeno",
        bloque=TipoActivo.Bloque.EFECTIVO,
    )

    response = cliente.post(
        reverse("patrimonio:activo_crear"),
        {
            "nombre": "Intruso",
            "tipo": str(ajeno.pk),
            "entidad_plataforma": "",
            "notas": "",
            "activo": "on",
            "importe_actual": "0,00",
            "importe_invertido": "",
            "cantidad": "",
        },
    )

    assert response.status_code == 200
    assert not Activo.objects.filter(nombre="Intruso").exists()


def test_editar_archivar_y_eliminar_activo_propio(cliente, tipo_cuenta, usuario):
    activo = crear_activo(usuario, tipo_cuenta)

    response = cliente.post(
        reverse("patrimonio:activo_editar", args=[activo.pk]),
        {
            "nombre": "Cajamar editada",
            "tipo": str(tipo_cuenta.pk),
            "entidad_plataforma": "Cajamar",
            "notas": "",
            "activo": "on",
            "importe_actual": "50,00",
            "importe_invertido": "",
            "cantidad": "",
        },
    )
    assert response.status_code == 302
    activo.refresh_from_db()
    assert activo.nombre == "Cajamar editada"
    assert activo.historial.count() == 1

    response = cliente.post(reverse("patrimonio:activo_alternar", args=[activo.pk]))
    assert response.status_code == 302
    activo.refresh_from_db()
    assert activo.activo is False

    response = cliente.post(reverse("patrimonio:activo_eliminar", args=[activo.pk]))
    assert response.status_code == 302
    assert not Activo.objects.filter(pk=activo.pk).exists()


def test_no_se_puede_editar_archivar_ni_eliminar_un_activo_ajeno(
    cliente, otro_usuario, tipo_cuenta
):
    ajeno = crear_activo(otro_usuario, tipo_cuenta, nombre="Ajeno")

    assert cliente.get(reverse("patrimonio:activo_editar", args=[ajeno.pk])).status_code == 404
    assert cliente.post(reverse("patrimonio:activo_alternar", args=[ajeno.pk])).status_code == 404
    assert cliente.post(reverse("patrimonio:activo_eliminar", args=[ajeno.pk])).status_code == 404
    assert Activo.objects.filter(pk=ajeno.pk).exists()


def test_actualizar_saldos_precarga_valores_y_guarda_historial(cliente, tipo_cuenta, usuario):
    activo = crear_activo(usuario, tipo_cuenta, valor="25.00")

    response = cliente.get(reverse("patrimonio:quick_update"))
    assert response.status_code == 200
    assert 'value="25,00"' in response.content.decode()

    response = cliente.post(
        reverse("patrimonio:quick_update"),
        {f"valor_{activo.pk}": "1.234,56"},
    )

    assert response.status_code == 302
    activo.refresh_from_db()
    assert activo.importe_actual == Decimal("1234.56")
    assert activo.historial.get().valor == Decimal("1234.56")


def test_actualizar_saldos_con_importe_invalido_no_guarda(cliente, tipo_cuenta, usuario):
    activo = crear_activo(usuario, tipo_cuenta, valor="25.00")

    response = cliente.post(
        reverse("patrimonio:quick_update"),
        {f"valor_{activo.pk}": "no-es-un-numero"},
    )

    assert response.status_code == 200
    activo.refresh_from_db()
    assert activo.importe_actual == Decimal("25.00")
    assert activo.historial.count() == 0


def test_detalle_activo_muestra_historial(cliente, tipo_cuenta, usuario):
    activo = crear_activo(usuario, tipo_cuenta, valor="25.00")
    HistorialValor.objects.create(activo=activo, fecha="2026-01-01", valor=Decimal("25.00"))

    response = cliente.get(reverse("patrimonio:activo_detalle", args=[activo.pk]))

    assert response.status_code == 200
    assert "Historial de valores" in response.content.decode()


def test_crear_editar_y_borrar_tipos(cliente, usuario, tipo_cuenta):
    response = cliente.post(
        reverse("patrimonio:tipo_crear"),
        {"nombre": "Oro", "bloque": TipoActivo.Bloque.INVERSION, "color": "amber"},
    )
    assert response.status_code == 302
    tipo = TipoActivo.objects.get(usuario=usuario, nombre="Oro")

    response = cliente.post(
        reverse("patrimonio:tipo_editar", args=[tipo.pk]),
        {"nombre": "Metales", "bloque": TipoActivo.Bloque.INVERSION, "color": "amber"},
    )
    assert response.status_code == 302
    tipo.refresh_from_db()
    assert tipo.nombre == "Metales"

    response = cliente.post(reverse("patrimonio:tipo_eliminar", args=[tipo.pk]))
    assert response.status_code == 302
    assert not TipoActivo.objects.filter(pk=tipo.pk).exists()


def test_tipo_en_uso_no_se_puede_borrar(cliente, tipo_cuenta, usuario):
    crear_activo(usuario, tipo_cuenta)

    response = cliente.post(reverse("patrimonio:tipo_eliminar", args=[tipo_cuenta.pk]))

    assert response.status_code == 200
    assert TipoActivo.objects.filter(pk=tipo_cuenta.pk).exists()


def test_cambiar_bloque_de_un_tipo_sincroniza_sus_activos(cliente, tipo_cuenta, usuario):
    activo = crear_activo(usuario, tipo_cuenta)

    response = cliente.post(
        reverse("patrimonio:tipo_editar", args=[tipo_cuenta.pk]),
        {
            "nombre": tipo_cuenta.nombre,
            "bloque": TipoActivo.Bloque.INVERSION,
            "color": tipo_cuenta.color,
        },
    )

    assert response.status_code == 302
    activo.refresh_from_db()
    assert activo.bloque == TipoActivo.Bloque.INVERSION


def test_no_se_puede_pasar_a_efectivo_un_tipo_con_importe_invertido(
    cliente, tipo_inversion, usuario
):
    activo = crear_activo(usuario, tipo_inversion)
    activo.importe_invertido = Decimal("100.00")
    activo.save(update_fields=["importe_invertido"])

    response = cliente.post(
        reverse("patrimonio:tipo_editar", args=[tipo_inversion.pk]),
        {
            "nombre": tipo_inversion.nombre,
            "bloque": TipoActivo.Bloque.EFECTIVO,
            "color": tipo_inversion.color,
        },
    )

    assert response.status_code == 200
    tipo_inversion.refresh_from_db()
    activo.refresh_from_db()
    assert tipo_inversion.bloque == TipoActivo.Bloque.INVERSION
    assert activo.bloque == TipoActivo.Bloque.INVERSION


def test_crear_activo_hace_rollback_si_falla_el_historial(cliente, tipo_cuenta, monkeypatch):
    def fallar_historial(*args, **kwargs):
        raise RuntimeError("Fallo forzado del histórico")

    monkeypatch.setattr(
        "apps.patrimonio.views.actualizar_valor_activo",
        fallar_historial,
    )

    with pytest.raises(RuntimeError):
        cliente.post(
            reverse("patrimonio:activo_crear"),
            {
                "nombre": "Sin histórico",
                "tipo": str(tipo_cuenta.pk),
                "entidad_plataforma": "",
                "notas": "",
                "activo": "on",
                "importe_actual": "10,00",
                "importe_invertido": "",
                "cantidad": "",
            },
        )

    assert not Activo.objects.filter(nombre="Sin histórico").exists()


def test_archivar_no_reescribe_la_evolucion_anterior(cliente, tipo_cuenta, usuario):
    from apps.patrimonio.services import evolucion_patrimonio

    activo = crear_activo(usuario, tipo_cuenta, valor="100.00")
    HistorialValor.objects.create(
        activo=activo,
        fecha="2026-01-01",
        valor=Decimal("100.00"),
    )
    antes = evolucion_patrimonio(usuario)

    response = cliente.post(reverse("patrimonio:activo_alternar", args=[activo.pk]))

    assert response.status_code == 302
    assert evolucion_patrimonio(usuario)["valores"] == antes["valores"]


def test_actualizar_saldos_conserva_todos_los_valores_al_mostrar_errores(
    cliente, tipo_cuenta, usuario
):
    valido = crear_activo(usuario, tipo_cuenta, nombre="Válido")
    invalido = crear_activo(usuario, tipo_cuenta, nombre="Inválido")

    response = cliente.post(
        reverse("patrimonio:quick_update"),
        {f"valor_{valido.pk}": "1.234,56", f"valor_{invalido.pk}": "incorrecto"},
    )
    contenido = response.content.decode()

    assert response.status_code == 200
    assert 'value="1.234,56"' in contenido
    assert 'value="incorrecto"' in contenido


def test_detalle_con_invertido_cero_no_muestra_porcentaje_cero(cliente, tipo_inversion, usuario):
    activo = crear_activo(usuario, tipo_inversion, valor="100.00")
    activo.importe_invertido = Decimal("0.00")
    activo.save(update_fields=["importe_invertido"])

    response = cliente.get(reverse("patrimonio:activo_detalle", args=[activo.pk]))
    contenido = response.content.decode()

    assert response.status_code == 200
    assert "0 %" not in contenido
    assert "—" in contenido


def test_filtro_tipo_gigante_se_ignora_en_lugar_de_fallar(cliente):
    response = cliente.get(reverse("patrimonio:dashboard"), {"tipo": "9" * 5000})

    assert response.status_code == 200
    assert response.context["filtros"]["tipo"] == ""
