"""Constantes de presentación del módulo de gastos."""

MESES: dict[int, str] = {
    1: "Enero",
    2: "Febrero",
    3: "Marzo",
    4: "Abril",
    5: "Mayo",
    6: "Junio",
    7: "Julio",
    8: "Agosto",
    9: "Septiembre",
    10: "Octubre",
    11: "Noviembre",
    12: "Diciembre",
}

MESES_CORTOS: dict[int, str] = {
    1: "Ene",
    2: "Feb",
    3: "Mar",
    4: "Abr",
    5: "May",
    6: "Jun",
    7: "Jul",
    8: "Ago",
    9: "Sep",
    10: "Oct",
    11: "Nov",
    12: "Dic",
}

TIPOS_GASTO = {
    "fijo": "Fijo",
    "opcional": "Opcional",
}


def nombre_mes(numero: int) -> str:
    """Devuelve el nombre completo del mes o una cadena vacía si no es válido."""
    return MESES.get(numero, "")
