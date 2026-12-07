"""Constantes del módulo de patrimonio."""

from __future__ import annotations

from .models import TipoActivo

#: Tipos de activo por defecto, ordenados por bloque y luego nombre.
TIPO_ACTIVO_DEFECTO: tuple[tuple[str, str, str], ...] = (
    # Bloque: Efectivo y cuentas banceras
    ("Cuenta bancaria", TipoActivo.Bloque.EFECTIVO, TipoActivo.Color.EMERALD),
    ("Efectivo", TipoActivo.Bloque.EFECTIVO, TipoActivo.Color.AMBER),
    # Bloque: Inversiones
    ("Criptomoneda", TipoActivo.Bloque.INVERSION, TipoActivo.Color.VIOLET),
    ("Acciones", TipoActivo.Bloque.INVERSION, TipoActivo.Color.SKY),
    ("Fondo/ETF", TipoActivo.Bloque.INVERSION, TipoActivo.Color.EMERALD),
    ("Otros", TipoActivo.Bloque.INVERSION, TipoActivo.Color.ROSE),
)


def crear_tipos_activo_por_defecto(usuario) -> None:
    """
    Crea los tipos de activo por defecto para un usuario si aún no tiene ninguno.

    Igual que crear_categorias_por_defecto en gastos, es perezoso y solo crea
    los tipos si el usuario no tiene ninguno definido.
    """
    if TipoActivo.objects.filter(usuario=usuario).exists():
        return
    for orden, (nombre, bloque, color) in enumerate(TIPO_ACTIVO_DEFECTO):
        TipoActivo.objects.get_or_create(
            usuario=usuario,
            nombre=nombre,
            defaults={"bloque": bloque, "color": color, "orden": orden},
        )
