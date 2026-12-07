"""Pruebas del comando de datos de ejemplo."""

import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.utils import timezone

from apps.ingresos.models import Ingreso

Usuario = get_user_model()


@pytest.mark.django_db
def test_seed_demo_crea_usuario_e_ingresos():
    call_command("seed_demo", usuario="demo", password="Demo12345!", verbosity=0)

    usuario = Usuario.objects.get(username="demo")
    assert usuario.check_password("Demo12345!")
    assert Ingreso.objects.filter(usuario=usuario).exists()
    assert not Ingreso.objects.filter(usuario=usuario, fecha__gt=timezone.localdate()).exists()
    assert not Ingreso.objects.filter(usuario=usuario).exclude(importe=0).exists()


@pytest.mark.django_db
def test_seed_demo_es_idempotente():
    call_command("seed_demo", usuario="demo", password="Demo12345!", verbosity=0)
    total = Ingreso.objects.count()

    call_command("seed_demo", usuario="demo", password="Demo12345!", verbosity=0)

    assert Ingreso.objects.count() == total
