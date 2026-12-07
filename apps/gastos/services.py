"""
Lógica de negocio del módulo de gastos.

Igual que en ingresos, toda la aritmética monetaria se hace con ``Decimal`` y
se redondea a dos decimales (ROUND_HALF_UP) mediante
``apps.core.formatting.cuantizar``.

La integración con ingresos se hace siempre a través de sus funciones de
servicio, nunca importando sus modelos: así ambos módulos pueden evolucionar
por separado.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from django.contrib.auth.models import AbstractBaseUser
from django.db.models import Q, QuerySet, Sum
from django.utils import timezone

from apps.core.formatting import cuantizar

from .constants import MESES_CORTOS
from .models import CategoriaGasto, GastoFijo, GastoFijoMensual, GastoOpcional

CATEGORIAS_POR_DEFECTO: tuple[tuple[str, str], ...] = (
    ("Vivienda", CategoriaGasto.Color.EMERALD),
    ("Comunicaciones", CategoriaGasto.Color.SKY),
    ("Transporte", CategoriaGasto.Color.AMBER),
    ("Alimentación", CategoriaGasto.Color.ROSE),
    ("Ocio", CategoriaGasto.Color.VIOLET),
    ("Ropa", CategoriaGasto.Color.ROSE),
    ("Suscripciones", CategoriaGasto.Color.VIOLET),
    ("Otros", CategoriaGasto.Color.SLATE),
)

CERO = Decimal("0.00")


@dataclass(frozen=True, slots=True)
class ResumenGastos:
    """Totales de gastos de un mes."""

    total_fijos: Decimal
    total_opcionales: Decimal
    total: Decimal
    numero_fijos: int
    numero_opcionales: int
    pendientes: int
    confirmados: int


@dataclass(frozen=True, slots=True)
class PuntoEvolucionGastos:
    """Punto mensual para el gráfico comparativo de gastos."""

    mes: int
    etiqueta: str
    fijos: Decimal
    opcionales: Decimal
    total: Decimal


@dataclass(frozen=True, slots=True)
class TotalCategoria:
    """Reparto de gasto por categoría en un mes."""

    categoria_id: int
    nombre: str
    color: str
    total: Decimal

    @property
    def color_hex(self) -> str:
        return {
            "emerald": "#10b981",
            "amber": "#f59e0b",
            "sky": "#0ea5e9",
            "violet": "#8b5cf6",
            "rose": "#f43f5e",
            "slate": "#64748b",
        }.get(self.color, "#64748b")


@dataclass(frozen=True, slots=True)
class PuntoGastoFijo:
    """Importe registrado de un gasto fijo en un mes."""

    anio: int
    mes: int
    etiqueta: str
    importe: Decimal
    confirmado: bool


@dataclass(frozen=True, slots=True)
class EvolucionGastoFijo:
    """Serie histórica de un gasto fijo y su media."""

    puntos: list[PuntoGastoFijo] = field(default_factory=list)
    media: Decimal = CERO
    total: Decimal = CERO

    @property
    def numero_meses(self) -> int:
        return len(self.puntos)


@dataclass(frozen=True, slots=True)
class MovimientoGasto:
    """Fila normalizada para el listado unificado de movimientos."""

    tipo: str
    pk: int
    concepto: str
    categoria_id: int
    categoria_nombre: str
    categoria_color: str
    importe: Decimal
    fecha: date
    anio: int
    mes: int
    confirmado: bool
    gasto_fijo_id: int | None = None


@dataclass(frozen=True, slots=True)
class ResumenFinanciero:
    """Ingresos, reserva y gastos del mes en una sola vista."""

    ingresos_total: Decimal
    reserva: Decimal
    disponible_ingresos: Decimal
    gastos_fijos: Decimal
    gastos_opcionales: Decimal
    gastos_total: Decimal
    libre: Decimal
    porcentaje: Decimal


# ---------------------------------------------------------------------------
# Categorías
# ---------------------------------------------------------------------------


def crear_categorias_por_defecto(usuario: AbstractBaseUser) -> None:
    """
    Crea las categorías iniciales del usuario si todavía no tiene ninguna.

    Es perezoso para no depender de señales: la primera pantalla que necesite
    categorías las crea. Si el usuario ya tiene categorías propias, no se toca
    nada.
    """
    if CategoriaGasto.objects.filter(usuario=usuario).exists():
        return
    for orden, (nombre, color) in enumerate(CATEGORIAS_POR_DEFECTO):
        CategoriaGasto.objects.get_or_create(
            usuario=usuario,
            nombre=nombre,
            defaults={"color": color, "orden": orden},
        )


def categorias_de_usuario(usuario: AbstractBaseUser) -> QuerySet[CategoriaGasto]:
    """Categorías del usuario, creando las de por defecto la primera vez."""
    crear_categorias_por_defecto(usuario)
    return CategoriaGasto.objects.filter(usuario=usuario).order_by("orden", "nombre")


# ---------------------------------------------------------------------------
# Querysets base
# ---------------------------------------------------------------------------


def gastos_fijos_de_usuario(usuario: AbstractBaseUser) -> QuerySet[GastoFijo]:
    return GastoFijo.objects.filter(usuario=usuario).select_related("categoria")


def gastos_opcionales_de_usuario(usuario: AbstractBaseUser) -> QuerySet[GastoOpcional]:
    return GastoOpcional.objects.filter(usuario=usuario).select_related("categoria")


def registros_fijos_del_mes(
    usuario: AbstractBaseUser, anio: int, mes: int
) -> QuerySet[GastoFijoMensual]:
    return GastoFijoMensual.objects.filter(
        gasto_fijo__usuario=usuario,
        anio=anio,
        mes=mes,
    ).select_related("gasto_fijo", "gasto_fijo__categoria")


# ---------------------------------------------------------------------------
# Generación de gastos fijos del mes
# ---------------------------------------------------------------------------


def _importe_sugerido(plantilla: GastoFijo, anio: int, mes: int) -> Decimal:
    """
    Importe con el que precargar un mes nuevo.

    Se usa el registro más reciente anterior al mes indicado y, si no existe,
    el importe estimado de la plantilla. Así el primer mes toma el estimado y
    los siguientes heredan el importe real del mes anterior.
    """
    anterior = (
        GastoFijoMensual.objects.filter(gasto_fijo=plantilla)
        .filter(Q(anio__lt=anio) | Q(anio=anio, mes__lt=mes))
        .order_by("-anio", "-mes")
        .first()
    )
    if anterior is not None:
        return cuantizar(anterior.importe)
    if plantilla.importe_estimado is not None:
        return cuantizar(plantilla.importe_estimado)
    return CERO


def asegurar_gastos_fijos_del_mes(
    usuario: AbstractBaseUser, anio: int, mes: int
) -> list[GastoFijoMensual]:
    """
    Crea los registros pendientes del mes para las plantillas activas.

    Es idempotente: si el registro ya existe no lo toca, de modo que respeta
    los importes que el usuario haya ajustado. Devuelve solo los creados.
    """
    plantillas = GastoFijo.objects.filter(usuario=usuario, activo=True)
    existentes = set(
        GastoFijoMensual.objects.filter(
            gasto_fijo__usuario=usuario,
            anio=anio,
            mes=mes,
        ).values_list("gasto_fijo_id", flat=True)
    )

    creados: list[GastoFijoMensual] = []
    for plantilla in plantillas:
        if plantilla.pk in existentes:
            continue
        creados.append(
            GastoFijoMensual.objects.create(
                gasto_fijo=plantilla,
                anio=anio,
                mes=mes,
                importe=_importe_sugerido(plantilla, anio, mes),
                confirmado=False,
            )
        )
    return creados


def actualizar_registro_fijo(
    registro: GastoFijoMensual,
    *,
    importe: Decimal | None = None,
    confirmado: bool | None = None,
) -> GastoFijoMensual:
    """Actualiza el importe y/o el estado de un registro mensual."""
    if importe is not None:
        registro.importe = cuantizar(importe)
    if confirmado is not None:
        registro.confirmado = confirmado
    registro.save(update_fields=["importe", "confirmado", "actualizado"])
    return registro


def confirmar_registro_fijo(
    registro: GastoFijoMensual, importe: Decimal | None = None
) -> GastoFijoMensual:
    """Marca un registro como confirmado, opcionalmente con un importe nuevo."""
    return actualizar_registro_fijo(registro, importe=importe, confirmado=True)


# ---------------------------------------------------------------------------
# Totales y series
# ---------------------------------------------------------------------------


def total_de_gastos_opcionales(queryset: QuerySet[GastoOpcional]) -> Decimal:
    """Suma un queryset de gastos opcionales ya filtrado."""
    total = queryset.aggregate(total=Sum("importe"))["total"]
    return cuantizar(total or CERO)


def resumen_mensual(
    usuario: AbstractBaseUser,
    anio: int,
    mes: int,
    *,
    generar: bool = True,
) -> ResumenGastos:
    """Totales de gastos fijos y opcionales del mes indicado."""
    if generar:
        asegurar_gastos_fijos_del_mes(usuario, anio, mes)

    fijos = GastoFijoMensual.objects.filter(
        gasto_fijo__usuario=usuario,
        anio=anio,
        mes=mes,
    )
    opcionales = GastoOpcional.objects.filter(
        usuario=usuario,
        fecha__year=anio,
        fecha__month=mes,
    )

    total_fijos = cuantizar(fijos.aggregate(total=Sum("importe"))["total"] or CERO)
    total_opcionales = cuantizar(opcionales.aggregate(total=Sum("importe"))["total"] or CERO)

    return ResumenGastos(
        total_fijos=total_fijos,
        total_opcionales=total_opcionales,
        total=cuantizar(total_fijos + total_opcionales),
        numero_fijos=fijos.count(),
        numero_opcionales=opcionales.count(),
        pendientes=fijos.filter(confirmado=False).count(),
        confirmados=fijos.filter(confirmado=True).count(),
    )


def evolucion_mensual(usuario: AbstractBaseUser, anio: int) -> list[PuntoEvolucionGastos]:
    """Comparativa de los 12 meses del año: fijos frente a opcionales."""
    fijos = [CERO for _ in range(12)]
    opcionales = [CERO for _ in range(12)]

    for mes, importe in (
        GastoFijoMensual.objects.filter(gasto_fijo__usuario=usuario, anio=anio)
        .values_list("mes", "importe")
        .iterator()
    ):
        fijos[mes - 1] += cuantizar(importe)

    for fecha, importe in (
        GastoOpcional.objects.filter(usuario=usuario, fecha__year=anio)
        .values_list("fecha", "importe")
        .iterator()
    ):
        opcionales[fecha.month - 1] += cuantizar(importe)

    puntos = []
    for mes in range(1, 13):
        total_fijos = cuantizar(fijos[mes - 1])
        total_opcionales = cuantizar(opcionales[mes - 1])
        puntos.append(
            PuntoEvolucionGastos(
                mes=mes,
                etiqueta=MESES_CORTOS[mes],
                fijos=total_fijos,
                opcionales=total_opcionales,
                total=cuantizar(total_fijos + total_opcionales),
            )
        )
    return puntos


def reparto_por_categoria(usuario: AbstractBaseUser, anio: int, mes: int) -> list[TotalCategoria]:
    """Reparto del gasto del mes entre categorías (fijos + opcionales)."""
    acumulado: dict[int, dict] = {}

    fijos = (
        GastoFijoMensual.objects.filter(
            gasto_fijo__usuario=usuario,
            anio=anio,
            mes=mes,
        )
        .values(
            "gasto_fijo__categoria_id",
            "gasto_fijo__categoria__nombre",
            "gasto_fijo__categoria__color",
        )
        .annotate(total=Sum("importe"))
    )
    for fila in fijos:
        categoria_id = fila["gasto_fijo__categoria_id"]
        entrada = acumulado.setdefault(
            categoria_id,
            {
                "nombre": fila["gasto_fijo__categoria__nombre"],
                "color": fila["gasto_fijo__categoria__color"],
                "total": CERO,
            },
        )
        entrada["total"] += cuantizar(fila["total"] or CERO)

    opcionales = (
        GastoOpcional.objects.filter(
            usuario=usuario,
            fecha__year=anio,
            fecha__month=mes,
        )
        .values("categoria_id", "categoria__nombre", "categoria__color")
        .annotate(total=Sum("importe"))
    )
    for fila in opcionales:
        categoria_id = fila["categoria_id"]
        entrada = acumulado.setdefault(
            categoria_id,
            {
                "nombre": fila["categoria__nombre"],
                "color": fila["categoria__color"],
                "total": CERO,
            },
        )
        entrada["total"] += cuantizar(fila["total"] or CERO)

    resultado = [
        TotalCategoria(
            categoria_id=categoria_id,
            nombre=datos["nombre"],
            color=datos["color"],
            total=cuantizar(datos["total"]),
        )
        for categoria_id, datos in acumulado.items()
        if datos["total"] > 0
    ]
    return sorted(resultado, key=lambda item: (-item.total, item.nombre.lower()))


def evolucion_gasto_fijo(gasto_fijo: GastoFijo) -> EvolucionGastoFijo:
    """
    Histórico de importes de una plantilla y su media.

    La media se calcula sobre los meses confirmados. Si todavía no hay ninguno,
    se usan los importes precargados para no mostrar una media vacía.
    """
    puntos = [
        PuntoGastoFijo(
            anio=registro.anio,
            mes=registro.mes,
            etiqueta=f"{MESES_CORTOS[registro.mes]} {registro.anio}",
            importe=cuantizar(registro.importe),
            confirmado=registro.confirmado,
        )
        for registro in gasto_fijo.registros.order_by("anio", "mes")
    ]

    confirmados = [punto.importe for punto in puntos if punto.confirmado]
    base = confirmados or [punto.importe for punto in puntos]
    media = cuantizar(sum(base, CERO) / len(base)) if base else CERO

    return EvolucionGastoFijo(
        puntos=puntos,
        media=media,
        total=cuantizar(sum((punto.importe for punto in puntos), CERO)),
    )


# ---------------------------------------------------------------------------
# Filtros y listados
# ---------------------------------------------------------------------------


def anios_disponibles(usuario: AbstractBaseUser) -> list[int]:
    """Años con algún gasto fijo registrado u opcional, del más reciente al más antiguo."""
    fijos = GastoFijoMensual.objects.filter(gasto_fijo__usuario=usuario).values_list(
        "anio", flat=True
    )
    opcionales = GastoOpcional.objects.filter(usuario=usuario).values_list("fecha__year", flat=True)
    return sorted(
        {int(anio) for anio in [*fijos, *opcionales] if anio is not None},
        reverse=True,
    )


def filtrar_gastos_opcionales(
    usuario: AbstractBaseUser,
    *,
    anio: int | None = None,
    mes: int | None = None,
    categoria_id: int | None = None,
) -> QuerySet[GastoOpcional]:
    """Aplica filtros validados al listado de gastos opcionales."""
    queryset = gastos_opcionales_de_usuario(usuario)
    if anio is not None:
        queryset = queryset.filter(fecha__year=anio)
    if mes is not None:
        queryset = queryset.filter(fecha__month=mes)
    if categoria_id is not None:
        queryset = queryset.filter(categoria_id=categoria_id)
    return queryset


def movimientos_del_periodo(
    usuario: AbstractBaseUser,
    *,
    anio: int | None = None,
    mes: int | None = None,
    tipo: str | None = None,
    categoria_id: int | None = None,
) -> list[MovimientoGasto]:
    """
    Une gastos fijos mensuales y opcionales en una lista normalizada.

    Los filtros de tipo y categoría se aplican antes de mezclar, y los importes
    se devuelven ya cuantizados.
    """
    if tipo not in {"fijo", "opcional"}:
        tipo = None

    movimientos: list[MovimientoGasto] = []

    if tipo in (None, "fijo"):
        fijos = GastoFijoMensual.objects.filter(gasto_fijo__usuario=usuario).select_related(
            "gasto_fijo__categoria"
        )
        if anio is not None:
            fijos = fijos.filter(anio=anio)
        if mes is not None:
            fijos = fijos.filter(mes=mes)
        if categoria_id is not None:
            fijos = fijos.filter(gasto_fijo__categoria_id=categoria_id)

        for registro in fijos:
            fecha = date(registro.anio, registro.mes, 1)
            movimientos.append(
                MovimientoGasto(
                    tipo="fijo",
                    pk=registro.pk,
                    concepto=registro.gasto_fijo.nombre,
                    categoria_id=registro.gasto_fijo.categoria_id,
                    categoria_nombre=registro.gasto_fijo.categoria.nombre,
                    categoria_color=registro.gasto_fijo.categoria.color,
                    importe=cuantizar(registro.importe),
                    fecha=fecha,
                    anio=registro.anio,
                    mes=registro.mes,
                    confirmado=registro.confirmado,
                    gasto_fijo_id=registro.gasto_fijo_id,
                )
            )

    if tipo in (None, "opcional"):
        opcionales = gastos_opcionales_de_usuario(usuario)
        if anio is not None:
            opcionales = opcionales.filter(fecha__year=anio)
        if mes is not None:
            opcionales = opcionales.filter(fecha__month=mes)
        if categoria_id is not None:
            opcionales = opcionales.filter(categoria_id=categoria_id)

        for gasto in opcionales:
            movimientos.append(
                MovimientoGasto(
                    tipo="opcional",
                    pk=gasto.pk,
                    concepto=gasto.concepto,
                    categoria_id=gasto.categoria_id,
                    categoria_nombre=gasto.categoria.nombre,
                    categoria_color=gasto.categoria.color,
                    importe=cuantizar(gasto.importe),
                    fecha=gasto.fecha,
                    anio=gasto.fecha.year,
                    mes=gasto.fecha.month,
                    confirmado=True,
                )
            )

    return sorted(
        movimientos,
        key=lambda movimiento: (movimiento.fecha, movimiento.concepto.lower()),
        reverse=True,
    )


# ---------------------------------------------------------------------------
# Integración con ingresos
# ---------------------------------------------------------------------------


def resumen_financiero_mensual(usuario: AbstractBaseUser, anio: int, mes: int) -> ResumenFinanciero:
    """
    Resumen conjunto de ingresos y gastos del mes.

    Importa las funciones de servicio de ingresos en tiempo de ejecución para
    que el módulo de gastos no dependa de sus modelos ni de su estructura
    interna.
    """
    from apps.ingresos.services import resumen_mensual as resumen_ingresos

    ingresos = resumen_ingresos(usuario, anio, mes)
    gastos = resumen_mensual(usuario, anio, mes)

    return ResumenFinanciero(
        ingresos_total=ingresos.total,
        reserva=ingresos.reserva,
        disponible_ingresos=ingresos.disponible,
        gastos_fijos=gastos.total_fijos,
        gastos_opcionales=gastos.total_opcionales,
        gastos_total=gastos.total,
        libre=cuantizar(ingresos.disponible - gastos.total),
        porcentaje=ingresos.porcentaje,
    )


def periodo_actual() -> tuple[int, int]:
    """Año y mes actuales según la zona horaria del proyecto."""
    hoy = timezone.localdate()
    return hoy.year, hoy.month
