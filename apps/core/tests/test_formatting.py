"""Pruebas de las utilidades de formato."""

from decimal import Decimal

import pytest

from apps.core.formatting import cuantizar, formatear_euros, formatear_porcentaje


@pytest.mark.parametrize(
    ("valor", "esperado"),
    [
        (Decimal("1234.56"), "1.234,56 €"),
        (Decimal("0"), "0,00 €"),
        (Decimal("99.9"), "99,90 €"),
        (Decimal("-12.5"), "-12,50 €"),
        (1234567.891, "1.234.567,89 €"),
    ],
)
def test_formatear_euros(valor, esperado):
    assert formatear_euros(valor) == esperado


def test_formatear_euros_sin_simbolo():
    assert formatear_euros(Decimal("10.5"), simbolo=False) == "10,50"


def test_formatear_euros_valor_invalido():
    assert formatear_euros(None) == "0,00 €"
    assert formatear_euros("no-es-un-numero") == "—"


@pytest.mark.parametrize(
    ("valor", "esperado"),
    [
        (Decimal("10"), "10 %"),
        (Decimal("7.50"), "7,5 %"),
        (Decimal("12.25"), "12,25 %"),
        (0, "0 %"),
    ],
)
def test_formatear_porcentaje(valor, esperado):
    assert formatear_porcentaje(valor) == esperado


def test_cuantizar_redondeo_financiero():
    assert cuantizar("10.005") == Decimal("10.01")
    assert cuantizar("10.004") == Decimal("10.00")
    assert cuantizar(Decimal("2.675")) == Decimal("2.68")
