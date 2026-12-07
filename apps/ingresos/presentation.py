"""Adaptadores de presentación: tarjetas y datos del gráfico."""

from __future__ import annotations

from django.contrib.auth.models import AbstractBaseUser

from apps.core.formatting import formatear_euros, formatear_porcentaje
from apps.core.modules import DashboardCard

from .constants import nombre_mes
from .services import (
    PuntoEvolucion,
    obtener_porcentaje_reserva,
    resumen_anual,
    resumen_mensual,
)


def tarjetas_resumen(usuario: AbstractBaseUser, anio: int, mes: int) -> list[DashboardCard]:
    """Construye las cuatro tarjetas del módulo para un periodo."""
    porcentaje = obtener_porcentaje_reserva(usuario)
    mensual = resumen_mensual(usuario, anio, mes, porcentaje)
    anual = resumen_anual(usuario, anio, porcentaje)
    movimientos = mensual.numero_ingresos
    etiqueta_movimientos = "movimiento" if movimientos == 1 else "movimientos"

    return [
        DashboardCard(
            label="Total del mes",
            value=formatear_euros(mensual.total),
            hint=f"{movimientos} {etiqueta_movimientos} registrados",
            icon="wallet",
            tone="emerald",
        ),
        DashboardCard(
            label="Reserva del mes",
            value=formatear_euros(mensual.reserva),
            hint=f"{formatear_porcentaje(porcentaje)} de tus ingresos",
            icon="piggy-bank",
            tone="amber",
        ),
        DashboardCard(
            label="Disponible tras la reserva",
            value=formatear_euros(mensual.disponible),
            hint="Lo que queda libre este mes",
            icon="banknote",
            tone="sky",
        ),
        DashboardCard(
            label="Total del año",
            value=formatear_euros(anual.total),
            hint=f"Reserva anual: {formatear_euros(anual.reserva)}",
            icon="trending-up",
            tone="violet",
        ),
    ]


def datos_grafico(evolucion: list[PuntoEvolucion]) -> dict:
    """Serializa la evolución para Chart.js (float solo para la capa visual)."""
    return {
        "labels": [punto.etiqueta for punto in evolucion],
        "total": [float(punto.total) for punto in evolucion],
        "reserva": [float(punto.reserva) for punto in evolucion],
    }


def etiqueta_periodo(anio: int, mes: int) -> str:
    """Ejemplo: ``Diciembre 2026``."""
    return f"{nombre_mes(mes)} {anio}"
