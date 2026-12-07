"""Filtros de plantilla para importes y porcentajes."""

from __future__ import annotations

from django import template

from apps.core.formatting import formatear_euros, formatear_porcentaje

register = template.Library()


@register.filter(name="eur")
def eur(value, decimales: int = 2) -> str:
    """Uso: ``{{ importe|eur }}`` → ``1.234,56 €``."""
    try:
        decimales = int(decimales)
    except (TypeError, ValueError):
        decimales = 2
    return formatear_euros(value, decimales=decimales)


@register.filter(name="porcentaje")
def porcentaje(value) -> str:
    """Uso: ``{{ ajustes.porcentaje_reserva|porcentaje }}`` → ``10 %``."""
    return formatear_porcentaje(value)
