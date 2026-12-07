"""
Lógica de negocio del módulo de ingresos.

Toda la aritmética monetaria se hace con ``Decimal`` y se redondea a dos
decimales (ROUND_HALF_UP) a través de ``apps.core.formatting.cuantizar``.

La reserva de cada ingreso se calcula y redondea individualmente. Los totales
suman esas reservas ya redondeadas para que las tarjetas y las filas siempre
cuadren al céntimo.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from decimal import Decimal

from django.contrib.auth.models import AbstractBaseUser
from django.db.models import QuerySet

from apps.core.formatting import cuantizar
from apps.core.services import obtener_ajustes

from .constants import MESES_CORTOS
from .models import Ingreso


@dataclass(frozen=True, slots=True)
class Desglose:
    """Resultado de aplicar la reserva a un conjunto de importes."""

    total: Decimal
    reserva: Decimal
    disponible: Decimal
    porcentaje: Decimal
    numero_ingresos: int


@dataclass(frozen=True, slots=True)
class PuntoEvolucion:
    """Punto mensual para el gráfico de evolución."""

    mes: int
    etiqueta: str
    total: Decimal
    reserva: Decimal
    disponible: Decimal


def obtener_porcentaje_reserva(usuario: AbstractBaseUser) -> Decimal:
    """Porcentaje configurado por el usuario (10 % por defecto)."""
    return obtener_ajustes(usuario).porcentaje_reserva


def calcular_reserva(importe: Decimal, porcentaje: Decimal) -> Decimal:
    """Calcula y redondea la reserva correspondiente a un importe."""
    return cuantizar(Decimal(importe) * Decimal(porcentaje) / Decimal("100"))


def calcular_disponible(importe: Decimal, porcentaje: Decimal) -> Decimal:
    """Importe restante después de apartar la reserva."""
    return cuantizar(Decimal(importe) - calcular_reserva(importe, porcentaje))


def calcular_desglose(importes: Iterable[Decimal], porcentaje: Decimal) -> Desglose:
    """Agrega importes y suma sus reservas redondeadas una a una."""
    porcentaje_decimal = Decimal(porcentaje)
    total = Decimal("0.00")
    reserva = Decimal("0.00")
    numero_ingresos = 0

    for importe in importes:
        valor = cuantizar(importe)
        total += valor
        reserva += calcular_reserva(valor, porcentaje_decimal)
        numero_ingresos += 1

    total = cuantizar(total)
    reserva = cuantizar(reserva)
    return Desglose(
        total=total,
        reserva=reserva,
        disponible=cuantizar(total - reserva),
        porcentaje=porcentaje_decimal,
        numero_ingresos=numero_ingresos,
    )


def ingresos_de_usuario(usuario: AbstractBaseUser) -> QuerySet[Ingreso]:
    """Queryset base con el aislamiento de datos por usuario."""
    return Ingreso.objects.filter(usuario=usuario)


def ingresos_del_mes(usuario: AbstractBaseUser, anio: int, mes: int) -> QuerySet[Ingreso]:
    return ingresos_de_usuario(usuario).filter(fecha__year=anio, fecha__month=mes)


def ingresos_del_anio(usuario: AbstractBaseUser, anio: int) -> QuerySet[Ingreso]:
    return ingresos_de_usuario(usuario).filter(fecha__year=anio)


def resumen_mensual(
    usuario: AbstractBaseUser,
    anio: int,
    mes: int,
    porcentaje: Decimal | None = None,
) -> Desglose:
    """Totales del mes indicado."""
    if porcentaje is None:
        porcentaje = obtener_porcentaje_reserva(usuario)
    return calcular_desglose(
        ingresos_del_mes(usuario, anio, mes).values_list("importe", flat=True),
        porcentaje,
    )


def resumen_anual(
    usuario: AbstractBaseUser,
    anio: int,
    porcentaje: Decimal | None = None,
) -> Desglose:
    """Totales del año indicado."""
    if porcentaje is None:
        porcentaje = obtener_porcentaje_reserva(usuario)
    return calcular_desglose(
        ingresos_del_anio(usuario, anio).values_list("importe", flat=True),
        porcentaje,
    )


def desglose_de_queryset(queryset: QuerySet[Ingreso], porcentaje: Decimal) -> Desglose:
    """Totales de un queryset ya filtrado (por ejemplo, el listado)."""
    return calcular_desglose(queryset.values_list("importe", flat=True), porcentaje)


def evolucion_mensual(
    usuario: AbstractBaseUser,
    anio: int,
    porcentaje: Decimal | None = None,
) -> list[PuntoEvolucion]:
    """Serie de 12 meses con ingresos, reserva y disponible."""
    if porcentaje is None:
        porcentaje = obtener_porcentaje_reserva(usuario)

    totales = [Decimal("0.00") for _ in range(12)]
    reservas = [Decimal("0.00") for _ in range(12)]

    filas = ingresos_del_anio(usuario, anio).values_list("fecha", "importe")
    for fecha, importe in filas.iterator():
        indice = fecha.month - 1
        valor = cuantizar(importe)
        totales[indice] += valor
        reservas[indice] += calcular_reserva(valor, porcentaje)

    puntos = []
    for mes in range(1, 13):
        total = cuantizar(totales[mes - 1])
        reserva = cuantizar(reservas[mes - 1])
        puntos.append(
            PuntoEvolucion(
                mes=mes,
                etiqueta=MESES_CORTOS[mes],
                total=total,
                reserva=reserva,
                disponible=cuantizar(total - reserva),
            )
        )
    return puntos


def anios_disponibles(usuario: AbstractBaseUser) -> list[int]:
    """Años con al menos un ingreso, del más reciente al más antiguo."""
    valores = ingresos_de_usuario(usuario).values_list("fecha__year", flat=True).distinct()
    return sorted({int(anio) for anio in valores if anio is not None}, reverse=True)


def filtrar_ingresos(
    usuario: AbstractBaseUser,
    *,
    anio: int | None = None,
    mes: int | None = None,
    categoria: str | None = None,
) -> QuerySet[Ingreso]:
    """Aplica filtros validados al listado de ingresos del usuario."""
    queryset = ingresos_de_usuario(usuario)
    if anio is not None:
        queryset = queryset.filter(fecha__year=anio)
    if mes is not None:
        queryset = queryset.filter(fecha__month=mes)
    if categoria and categoria in Ingreso.Categoria.values:
        queryset = queryset.filter(categoria=categoria)
    return queryset
