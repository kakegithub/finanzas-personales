"""Utilidades de formato para importes y porcentajes en español."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from django.utils.formats import number_format

CENTIMOS = Decimal("0.01")


def cuantizar(valor: Decimal | int | str) -> Decimal:
    """Redondea a dos decimales con el criterio financiero habitual (half-up)."""
    return Decimal(valor).quantize(CENTIMOS, rounding=ROUND_HALF_UP)


def _a_decimal(valor: Decimal | int | str | None) -> Decimal | None:
    if valor is None or valor == "":
        return Decimal("0")
    try:
        return Decimal(valor)
    except (InvalidOperation, TypeError, ValueError):
        return None


def formatear_euros(
    valor: Decimal | int | str | None,
    *,
    decimales: int = 2,
    simbolo: bool = True,
) -> str:
    """Formatea un importe como ``1.234,56 €`` respetando la configuración local."""
    numero = _a_decimal(valor)
    if numero is None:
        return "—"
    texto = number_format(
        numero,
        decimal_pos=decimales,
        use_l10n=True,
        force_grouping=True,
    )
    return f"{texto} €" if simbolo else texto


def formatear_porcentaje(valor: Decimal | int | str | None) -> str:
    """Formatea un porcentaje sin decimales innecesarios: ``10 %``, ``7,5 %``."""
    numero = _a_decimal(valor)
    if numero is None:
        return "—"
    texto = number_format(
        numero,
        decimal_pos=2,
        use_l10n=True,
        force_grouping=True,
    )
    if "," in texto:
        texto = texto.rstrip("0").rstrip(",")
    return f"{texto} %"
