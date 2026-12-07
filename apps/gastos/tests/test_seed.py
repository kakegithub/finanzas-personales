"""Pruebas del comando de datos de ejemplo de gastos."""

import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.utils import timezone

from apps.gastos.models import CategoriaGasto, GastoFijo, GastoFijoMensual, GastoOpcional

Usuario = get_user_model()


@pytest.mark.django_db
def test_seed_gastos_crea_categorias_plantillas_y_movimientos():
    call_command("seed_gastos", usuario="demo", verbosity=0)

    usuario = Usuario.objects.get(username="demo")
    assert CategoriaGasto.objects.filter(usuario=usuario).exists()
    assert GastoFijo.objects.filter(usuario=usuario).exists()
    assert GastoOpcional.objects.filter(usuario=usuario).exists()
    assert GastoFijoMensual.objects.filter(gasto_fijo__usuario=usuario).exists()
    assert not GastoOpcional.objects.filter(
        usuario=usuario, fecha__gt=timezone.localdate()
    ).exists()


@pytest.mark.django_db
def test_seed_gastos_es_idempotente():
    call_command("seed_gastos", usuario="demo", verbosity=0)
    totales = (
        CategoriaGasto.objects.count(),
        GastoFijo.objects.count(),
        GastoFijoMensual.objects.count(),
        GastoOpcional.objects.count(),
    )

    call_command("seed_gastos", usuario="demo", verbosity=0)

    assert totales == (
        CategoriaGasto.objects.count(),
        GastoFijo.objects.count(),
        GastoFijoMensual.objects.count(),
        GastoOpcional.objects.count(),
    )


@pytest.mark.django_db
def test_seed_gastos_siembra_todos_los_importes_a_cero():
    call_command("seed_gastos", usuario="demo", verbosity=0)

    usuario = Usuario.objects.get(username="demo")
    fijos = GastoFijo.objects.filter(usuario=usuario)
    assert fijos.exists()
    assert not fijos.exclude(importe_estimado=0).exists()
    assert (
        not GastoFijoMensual.objects.filter(gasto_fijo__usuario=usuario).exclude(importe=0).exists()
    )
    assert not GastoOpcional.objects.filter(usuario=usuario).exclude(importe=0).exists()


@pytest.mark.django_db
def test_seed_gastos_reset_elimina_y_vuelve_a_crear():
    call_command("seed_gastos", usuario="demo", verbosity=0)
    GastoOpcional.objects.create(
        usuario=Usuario.objects.get(username="demo"),
        concepto="Temporal",
        importe="1.00",
        categoria=CategoriaGasto.objects.filter(usuario__username="demo").first(),
    )

    call_command("seed_gastos", usuario="demo", reset=True, verbosity=0)

    assert not GastoOpcional.objects.filter(concepto="Temporal").exists()
    assert GastoFijo.objects.filter(usuario__username="demo").exists()
