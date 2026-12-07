"""Pruebas de consistencia del admin con el histórico de patrimonio."""

from decimal import Decimal

import pytest
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.test import RequestFactory

from apps.patrimonio.admin import ActivoAdmin
from apps.patrimonio.models import Activo, TipoActivo

Usuario = get_user_model()


@pytest.mark.django_db
def test_admin_crea_historial_en_el_alta_y_en_cada_cambio_de_valor():
    usuario = Usuario.objects.create_user(
        username="admin-patrimonio",
        email="admin-patrimonio@example.com",
        password="ClaveSegura123!",
    )
    tipo = TipoActivo.objects.create(
        usuario=usuario,
        nombre="Cuenta",
        bloque=TipoActivo.Bloque.EFECTIVO,
    )
    activo = Activo(
        usuario=usuario,
        tipo=tipo,
        bloque=tipo.bloque,
        nombre="Cuenta admin",
        importe_actual=Decimal("10.00"),
    )
    model_admin = ActivoAdmin(Activo, admin.site)
    request = RequestFactory().post("/admin/")

    model_admin.save_model(request, activo, form=None, change=False)
    assert activo.historial.get().valor == Decimal("10.00")

    activo.importe_actual = Decimal("25.50")
    model_admin.save_model(request, activo, form=None, change=True)

    assert activo.historial.count() == 2
    assert activo.historial.latest("creado").valor == Decimal("25.50")
