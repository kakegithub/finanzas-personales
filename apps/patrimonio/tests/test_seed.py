"""Pruebas del comando de datos iniciales de patrimonio."""

from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command

from apps.patrimonio.models import Activo, HistorialValor, TipoActivo

Usuario = get_user_model()


@pytest.mark.django_db
def test_seed_patrimonio_es_idempotente_y_crea_valores_cero():
    usuario = Usuario.objects.create_user(
        username="seed-patrimonio",
        email="seed-patrimonio@example.com",
        password="ClaveSegura123!",
    )

    call_command("seed_patrimonio", usuario=usuario.username, verbosity=0)
    call_command("seed_patrimonio", usuario=usuario.username, verbosity=0)

    assert TipoActivo.objects.filter(usuario=usuario).count() == 6
    assert Activo.objects.filter(usuario=usuario).count() == 8
    assert HistorialValor.objects.filter(activo__usuario=usuario).count() == 8
    assert set(Activo.objects.filter(usuario=usuario).values_list("importe_actual", flat=True)) == {
        Decimal("0.00")
    }
    assert Activo.objects.get(usuario=usuario, nombre="Efectivo en mano").tipo.nombre == "Efectivo"
    assert Activo.objects.get(usuario=usuario, nombre="Fondo/ETF").tipo.nombre == "Fondo/ETF"


@pytest.mark.django_db
def test_seed_patrimonio_reset_solo_reinicia_el_patrimonio_del_usuario():
    usuario = Usuario.objects.create_user(
        username="reset-patrimonio",
        email="reset-patrimonio@example.com",
        password="ClaveSegura123!",
    )
    call_command("seed_patrimonio", usuario=usuario.username, verbosity=0)
    activo = Activo.objects.get(usuario=usuario, nombre="Cajamar")
    activo.importe_actual = Decimal("100.00")
    activo.save(update_fields=["importe_actual"])

    call_command("seed_patrimonio", usuario=usuario.username, reset=True, verbosity=0)

    activo = Activo.objects.get(usuario=usuario, nombre="Cajamar")
    assert activo.importe_actual == Decimal("0.00")
    assert Activo.objects.filter(usuario=usuario).count() == 8
    assert HistorialValor.objects.filter(activo__usuario=usuario).count() == 8


@pytest.mark.django_db
def test_seed_patrimonio_completa_los_tipos_aunque_el_usuario_tenga_otros():
    usuario = Usuario.objects.create_user(
        username="tipos-incompletos",
        email="tipos-incompletos@example.com",
        password="ClaveSegura123!",
    )
    TipoActivo.objects.create(
        usuario=usuario,
        nombre="Tipo personalizado",
        bloque=TipoActivo.Bloque.INVERSION,
    )

    call_command("seed_patrimonio", usuario=usuario.username, verbosity=0)
    call_command("seed_patrimonio", usuario=usuario.username, verbosity=0)

    assert TipoActivo.objects.filter(usuario=usuario, nombre="Tipo personalizado").exists()
    assert TipoActivo.objects.filter(usuario=usuario).count() == 7
    assert Activo.objects.filter(usuario=usuario).count() == 8
    assert HistorialValor.objects.filter(activo__usuario=usuario).count() == 8
