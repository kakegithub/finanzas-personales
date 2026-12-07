"""Filtros propios del módulo de ingresos."""

from __future__ import annotations

from django import template

from apps.ingresos.services import calcular_disponible, calcular_reserva

register = template.Library()


@register.filter(name="reserva")
def reserva(importe, porcentaje):
    """Uso: ``{{ ingreso.importe|reserva:porcentaje_reserva|eur }}``."""
    return calcular_reserva(importe, porcentaje)


@register.filter(name="disponible")
def disponible(importe, porcentaje):
    """Importe restante tras la reserva."""
    return calcular_disponible(importe, porcentaje)
