"""Adaptadores de presentación del módulo de gastos."""

from __future__ import annotations

from django.contrib.auth.models import AbstractBaseUser

from apps.core.formatting import formatear_euros, formatear_porcentaje
from apps.core.modules import DashboardCard

from .constants import nombre_mes
from .services import (
    EvolucionGastoFijo,
    PuntoEvolucionGastos,
    TotalCategoria,
    periodo_actual,
    resumen_financiero_mensual,
    resumen_mensual,
)

COLORES_HEX = {
    "emerald": "#10b981",
    "amber": "#f59e0b",
    "sky": "#0ea5e9",
    "violet": "#8b5cf6",
    "rose": "#f43f5e",
    "slate": "#64748b",
}


def tarjetas_resumen(usuario: AbstractBaseUser, anio: int, mes: int) -> list[DashboardCard]:
    """Cuatro tarjetas con los totales del módulo para un periodo."""
    gastos = resumen_mensual(usuario, anio, mes)
    financiero = resumen_financiero_mensual(usuario, anio, mes)

    if gastos.pendientes:
        texto_pendientes = (
            f"{gastos.pendientes} pendiente"
            if gastos.pendientes == 1
            else f"{gastos.pendientes} pendientes"
        )
        hint_fijos = f"{texto_pendientes} de confirmar"
    else:
        hint_fijos = (
            f"{gastos.numero_fijos} gasto fijo"
            if gastos.numero_fijos == 1
            else f"{gastos.numero_fijos} gastos fijos"
        )

    movimientos = gastos.numero_fijos + gastos.numero_opcionales
    return [
        DashboardCard(
            label="Gastos fijos",
            value=formatear_euros(gastos.total_fijos),
            hint=hint_fijos,
            icon="receipt",
            tone="amber",
        ),
        DashboardCard(
            label="Gastos opcionales",
            value=formatear_euros(gastos.total_opcionales),
            hint=(
                f"{gastos.numero_opcionales} movimiento"
                if gastos.numero_opcionales == 1
                else f"{gastos.numero_opcionales} movimientos"
            ),
            icon="shopping-bag",
            tone="sky",
        ),
        DashboardCard(
            label="Total gastos del mes",
            value=formatear_euros(gastos.total),
            hint=(
                f"{movimientos} movimiento" if movimientos == 1 else f"{movimientos} movimientos"
            ),
            icon="credit-card",
            tone="violet",
        ),
        DashboardCard(
            label="Libre tras reserva y gastos",
            value=formatear_euros(financiero.libre),
            hint=(
                f"Ingresos {formatear_euros(financiero.ingresos_total)} · "
                f"reserva {formatear_euros(financiero.reserva)}"
            ),
            icon="piggy-bank",
            tone="emerald",
        ),
    ]


def tarjetas_dashboard(usuario: AbstractBaseUser) -> list[DashboardCard]:
    """Tarjetas que el módulo publica en el dashboard global."""
    anio, mes = periodo_actual()
    gastos = resumen_mensual(usuario, anio, mes)
    financiero = resumen_financiero_mensual(usuario, anio, mes)
    return [
        DashboardCard(
            label="Gastos del mes",
            value=formatear_euros(gastos.total),
            hint=(
                f"Fijos {formatear_euros(gastos.total_fijos)} · "
                f"opcionales {formatear_euros(gastos.total_opcionales)}"
            ),
            icon="credit-card",
            tone="violet",
        ),
        DashboardCard(
            label="Libre este mes",
            value=formatear_euros(financiero.libre),
            hint=f"Tras reserva del {formatear_porcentaje(financiero.porcentaje)} y gastos",
            icon="piggy-bank",
            tone="emerald",
        ),
    ]


def datos_grafico_evolucion(puntos: list[PuntoEvolucionGastos]) -> dict:
    """Serializa la comparativa mensual para Chart.js."""
    return {
        "labels": [punto.etiqueta for punto in puntos],
        "fijos": [float(punto.fijos) for punto in puntos],
        "opcionales": [float(punto.opcionales) for punto in puntos],
        "total": [float(punto.total) for punto in puntos],
    }


def datos_grafico_categorias(reparto: list[TotalCategoria]) -> dict:
    """Serializa el reparto por categoría para el gráfico de tarta."""
    return {
        "labels": [item.nombre for item in reparto],
        "valores": [float(item.total) for item in reparto],
        "colores": [COLORES_HEX.get(item.color, COLORES_HEX["slate"]) for item in reparto],
    }


def datos_grafico_gasto_fijo(evolucion: EvolucionGastoFijo) -> dict:
    """Serie histórica de una plantilla para su página de detalle."""
    return {
        "labels": [punto.etiqueta for punto in evolucion.puntos],
        "importes": [float(punto.importe) for punto in evolucion.puntos],
        "media": float(evolucion.media),
    }


def etiqueta_periodo(anio: int, mes: int) -> str:
    """Ejemplo: ``Diciembre 2026``."""
    return f"{nombre_mes(mes)} {anio}"
