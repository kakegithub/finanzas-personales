"""Lógica de negocio del módulo de patrimonio."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal
from typing import TYPE_CHECKING

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import QuerySet
from django.utils import timezone

from apps.core.formatting import cuantizar

from .constants import crear_tipos_activo_por_defecto
from .models import Activo, HistorialValor, TipoActivo

if TYPE_CHECKING:
    from django.contrib.auth.models import AbstractBaseUser

CERO = Decimal("0.00")


# ---------------------------------------------------------------------------
# Querysets base y aislamiento por usuario
# ---------------------------------------------------------------------------


def tipos_de_usuario(usuario: AbstractBaseUser) -> QuerySet[TipoActivo]:
    """Devuelve los tipos del usuario y crea los iniciales si no tiene ninguno."""
    crear_tipos_activo_por_defecto(usuario)
    return TipoActivo.objects.filter(usuario=usuario).order_by("bloque", "orden", "nombre")


def activos_de_usuario(usuario: AbstractBaseUser) -> QuerySet[Activo]:
    return Activo.objects.filter(usuario=usuario).select_related("tipo")


def activos_activos(usuario: AbstractBaseUser) -> QuerySet[Activo]:
    return activos_de_usuario(usuario).filter(activo=True)


def activos_archivados(usuario: AbstractBaseUser) -> QuerySet[Activo]:
    return activos_de_usuario(usuario).filter(activo=False)


# ---------------------------------------------------------------------------
# Totales, reparto y ganancias
# ---------------------------------------------------------------------------


def _filtrar_por_bloque(
    queryset: QuerySet[Activo],
    *,
    solo_efectivo: bool,
    solo_inversiones: bool,
) -> QuerySet[Activo]:
    if solo_efectivo and not solo_inversiones:
        return queryset.filter(bloque=TipoActivo.Bloque.EFECTIVO)
    if solo_inversiones and not solo_efectivo:
        return queryset.filter(bloque=TipoActivo.Bloque.INVERSION)
    return queryset


def total_patrimonio(
    usuario: AbstractBaseUser,
    *,
    solo_efectivo: bool = False,
    solo_inversiones: bool = False,
) -> dict:
    """Devuelve el total de activos no archivados y su reparto por bloques y tipos."""
    activos = _filtrar_por_bloque(
        activos_activos(usuario),
        solo_efectivo=solo_efectivo,
        solo_inversiones=solo_inversiones,
    )
    por_bloque: dict[str, Decimal] = defaultdict(lambda: CERO)
    por_tipo: dict[int, dict] = {}

    for activo in activos:
        valor = cuantizar(activo.importe_actual)
        por_bloque[activo.bloque] += valor
        if activo.tipo_id not in por_tipo:
            por_tipo[activo.tipo_id] = {
                "nombre": activo.tipo.nombre,
                "total": CERO,
                "color_hex": activo.tipo.color_hex,
                "bloque": activo.bloque,
            }
        por_tipo[activo.tipo_id]["total"] += valor

    efectivo = cuantizar(por_bloque[TipoActivo.Bloque.EFECTIVO])
    inversiones = cuantizar(por_bloque[TipoActivo.Bloque.INVERSION])
    desglose = sorted(
        (
            {**datos, "total": cuantizar(datos["total"])}
            for datos in por_tipo.values()
            if datos["total"] != CERO
        ),
        key=lambda datos: (-datos["total"], datos["nombre"]),
    )

    return {
        "efectivo": efectivo,
        "inversiones": inversiones,
        "total": cuantizar(efectivo + inversiones),
        "desglose_por_tipo": desglose,
    }


def desglose_por_bloque(usuario: AbstractBaseUser) -> dict[str, Decimal]:
    """Contrato pequeño para otros módulos: efectivo, inversiones y total."""
    totales = total_patrimonio(usuario)
    return {
        "efectivo": totales["efectivo"],
        "inversiones": totales["inversiones"],
        "total": totales["total"],
    }


def ganancia_por_activo(activo: Activo) -> dict[str, Decimal | None] | None:
    """Calcula la ganancia de una inversión sin formatearla para presentación."""
    if not activo.es_inversion or activo.importe_invertido is None:
        return None
    return {
        "eur": activo.ganancia_eur,
        "porcentaje": activo.ganancia_porcentaje,
    }


# ---------------------------------------------------------------------------
# Histórico y evolución
# ---------------------------------------------------------------------------


def historial_valores(activo: Activo) -> list[HistorialValor]:
    return list(activo.historial.order_by("-fecha", "-creado"))


def evolucion_patrimonio(
    usuario: AbstractBaseUser,
    *,
    solo_efectivo: bool = False,
    solo_inversiones: bool = False,
    ultimos_dias: int | None = None,
) -> dict[str, list]:
    """Reconstruye el patrimonio usando el último valor conocido de cada activo."""
    todos_los_activos = list(activos_de_usuario(usuario).prefetch_related("historial"))
    seleccionados = [
        activo
        for activo in todos_los_activos
        if (not solo_efectivo or activo.bloque == TipoActivo.Bloque.EFECTIVO)
        and (not solo_inversiones or activo.bloque == TipoActivo.Bloque.INVERSION)
    ]
    if solo_efectivo and solo_inversiones:
        seleccionados = todos_los_activos

    fechas = sorted(
        {registro.fecha for activo in todos_los_activos for registro in activo.historial.all()}
    )
    if ultimos_dias is not None:
        limite = timezone.localdate() - timedelta(days=ultimos_dias)
        fechas = [fecha for fecha in fechas if fecha >= limite]
    if not fechas:
        return {"labels": [], "valores": [], "fechas": []}

    # Para cada activo y fecha nos quedamos con el último registro de ese día.
    historiales: dict[int, dict[date, Decimal]] = {}
    for activo in seleccionados:
        por_fecha: dict[date, Decimal] = {}
        for registro in sorted(activo.historial.all(), key=lambda item: (item.fecha, item.creado)):
            por_fecha[registro.fecha] = cuantizar(registro.valor)
        historiales[activo.pk] = por_fecha

    def participa_en_fecha(activo: Activo, fecha: date) -> bool:
        if activo.activo:
            return True
        return activo.archivado_en is not None and fecha < activo.archivado_en

    actuales = {activo.pk: CERO for activo in seleccionados}
    valores: list[Decimal] = []
    for fecha in fechas:
        for activo in seleccionados:
            if fecha in historiales[activo.pk]:
                actuales[activo.pk] = historiales[activo.pk][fecha]
        total = sum(
            (actuales[activo.pk] for activo in seleccionados if participa_en_fecha(activo, fecha)),
            CERO,
        )
        valores.append(cuantizar(total))

    return {
        "labels": [fecha.strftime("%d/%m/%Y") for fecha in fechas],
        "valores": valores,
        "fechas": [fecha.isoformat() for fecha in fechas],
    }


# ---------------------------------------------------------------------------
# Archivo y actualización manual de valores
# ---------------------------------------------------------------------------


@transaction.atomic
def cambiar_estado_activo(instancia: Activo, *, activo: bool) -> Activo:
    """Archiva o reactiva conservando la fecha necesaria para la evolución."""
    if instancia.activo == activo:
        return instancia
    instancia.activo = activo
    instancia.archivado_en = None if activo else timezone.localdate()
    instancia.save(update_fields=["activo", "archivado_en", "actualizado"])
    return instancia


@transaction.atomic
def actualizar_valor_activo(
    activo: Activo,
    valor_nuevo: Decimal,
    *,
    usuario: AbstractBaseUser | None = None,
    fecha: date | None = None,
) -> HistorialValor:
    """Guarda un nuevo valor y añade un registro al histórico sin sobrescribirlo."""
    if usuario is not None and activo.usuario_id != usuario.pk:
        raise PermissionDenied("No puedes actualizar un activo de otro usuario.")
    if valor_nuevo < 0:
        raise ValidationError("El valor actual no puede ser negativo.")

    valor = cuantizar(valor_nuevo)
    activo.importe_actual = valor
    activo.save(update_fields=["importe_actual", "actualizado"])
    return HistorialValor.objects.create(
        activo=activo,
        fecha=fecha or timezone.localdate(),
        valor=valor,
    )


@transaction.atomic
def actualizar_todos_los_valores(
    usuario: AbstractBaseUser,
    valores: dict[int, Decimal],
) -> list[HistorialValor]:
    """Actualiza solo activos propios cuyo valor haya cambiado."""
    creados: list[HistorialValor] = []
    activos = activos_activos(usuario).filter(pk__in=valores).in_bulk()
    for activo_id, nuevo_valor in valores.items():
        activo = activos.get(activo_id)
        if activo is None:
            continue
        valor = cuantizar(nuevo_valor)
        if valor == cuantizar(activo.importe_actual):
            continue
        creados.append(actualizar_valor_activo(activo, valor, usuario=usuario))
    return creados


# ---------------------------------------------------------------------------
# Futura actualización automática de precios
# ---------------------------------------------------------------------------


def actualizar_precios_activos(usuario: AbstractBaseUser) -> dict:
    """Punto de extensión para futuras APIs; actualmente no modifica ningún valor."""
    return {
        "actualizados": 0,
        "mensaje": "La actualización automática de precios aún no está configurada.",
        "total_antes": total_patrimonio(usuario)["total"],
    }
