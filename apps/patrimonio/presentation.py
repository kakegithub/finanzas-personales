"""Serialización de tarjetas y gráficos del módulo de patrimonio."""

from __future__ import annotations

from typing import TYPE_CHECKING

from apps.core.formatting import formatear_euros
from apps.core.modules import DashboardCard

from .models import Activo, TipoActivo
from .services import activos_activos, evolucion_patrimonio, total_patrimonio

if TYPE_CHECKING:
    from django.contrib.auth.models import AbstractBaseUser


def tarjeta_patrimonio_total(usuario: AbstractBaseUser) -> DashboardCard:
    """Tarjeta única que el módulo expone al dashboard principal."""
    total = total_patrimonio(usuario)
    return DashboardCard(
        label="Patrimonio total",
        value=formatear_euros(total["total"]),
        hint=(
            f"{formatear_euros(total['efectivo'])} en efectivo · "
            f"{formatear_euros(total['inversiones'])} en inversiones"
        ),
        icon="landmark",
        tone="violet",
    )


def tarjetas_patrimonio(usuario: AbstractBaseUser) -> list[DashboardCard]:
    """Tarjetas de efectivo, inversiones y patrimonio total del panel del módulo."""
    total = total_patrimonio(usuario)
    return [
        DashboardCard(
            label="Efectivo y cuentas",
            value=formatear_euros(total["efectivo"]),
            hint="Dinero líquido en cuentas y efectivo",
            icon="landmark",
            tone="emerald",
        ),
        DashboardCard(
            label="Inversiones",
            value=formatear_euros(total["inversiones"]),
            hint="Valor actual de tus inversiones",
            icon="chart-pie",
            tone="sky",
        ),
        DashboardCard(
            label="Patrimonio total",
            value=formatear_euros(total["total"]),
            hint="Efectivo e inversiones, sin activos archivados",
            icon="wallet-cards",
            tone="violet",
        ),
    ]


def _donut(activos: list[Activo], *, por_tipo: bool) -> dict:
    agrupados: dict[str, dict] = {}
    for activo in activos:
        if activo.importe_actual <= 0:
            continue
        nombre = activo.tipo.nombre if por_tipo else activo.nombre
        if nombre not in agrupados:
            agrupados[nombre] = {"valor": 0.0, "color": activo.tipo.color_hex}
        agrupados[nombre]["valor"] += float(activo.importe_actual)

    ordenados = sorted(agrupados.items(), key=lambda item: -item[1]["valor"])
    return {
        "labels": [nombre for nombre, _ in ordenados],
        "valores": [datos["valor"] for _, datos in ordenados],
        "colores": [datos["color"] for _, datos in ordenados],
        "puntos": [
            {"label": nombre, "valor": formatear_euros(datos["valor"])}
            for nombre, datos in ordenados
        ],
    }


def datos_grafico_patrimonio_tipo(usuario: AbstractBaseUser) -> dict:
    return _donut(list(activos_activos(usuario)), por_tipo=True)


def datos_grafico_patrimonio_cuenta(usuario: AbstractBaseUser) -> dict:
    return _donut(list(activos_activos(usuario)), por_tipo=False)


def datos_grafico_evolucion_patrimonio(
    usuario: AbstractBaseUser,
    bloque: str = "",
) -> dict:
    """Datos de línea para todo el patrimonio o para un bloque concreto."""
    evolucion = evolucion_patrimonio(
        usuario,
        solo_efectivo=bloque == TipoActivo.Bloque.EFECTIVO,
        solo_inversiones=bloque == TipoActivo.Bloque.INVERSION,
    )
    return {
        "labels": evolucion["labels"],
        "valores": [float(valor) for valor in evolucion["valores"]],
        "puntos": [
            {"label": label, "valor": formatear_euros(valor)}
            for label, valor in zip(evolucion["labels"], evolucion["valores"], strict=True)
        ],
    }


def datos_grafico_activo(activo: Activo) -> dict:
    """Evolución cronológica de una sola cuenta o inversión."""
    registros = sorted(activo.historial.all(), key=lambda item: (item.fecha, item.creado))
    return {
        "labels": [registro.fecha.strftime("%d/%m/%Y") for registro in registros],
        "valores": [float(registro.valor) for registro in registros],
    }
