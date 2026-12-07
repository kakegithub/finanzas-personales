"""
Formatos españoles del proyecto.

Sobrescribe los formatos incluidos en Django para mantener el estilo
tradicional en español: punto como separador de miles y coma como separador
decimal (``1.234,56``). También se fijan las fechas en formato ``d/m/Y``.
"""

DATE_FORMAT = "d/m/Y"
SHORT_DATE_FORMAT = "d/m/Y"
DATETIME_FORMAT = "d/m/Y H:i"
SHORT_DATETIME_FORMAT = "d/m/Y H:i"

DECIMAL_SEPARATOR = ","
THOUSAND_SEPARATOR = "."
NUMBER_GROUPING = 3

FIRST_DAY_OF_WEEK = 1
