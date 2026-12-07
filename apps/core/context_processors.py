"""Context processors compartidos."""

from __future__ import annotations

from django.http import HttpRequest

from .modules import get_finance_modules


def navegacion(request: HttpRequest) -> dict:
    """Expone en todas las plantillas los módulos que deben aparecer en el menú."""
    items = []
    for config in get_finance_modules():
        item = config.get_nav_item()
        if item is not None:
            items.append(item)
    return {"modulos_navegacion": items}
