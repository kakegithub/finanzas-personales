"""AppConfig del núcleo y contrato para registrar nuevos módulos."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from django.apps import AppConfig, apps
from django.urls import NoReverseMatch, reverse

if TYPE_CHECKING:
    from django.contrib.auth.models import AbstractBaseUser


@dataclass(frozen=True, slots=True)
class NavItem:
    """Elemento de navegación que se pinta automáticamente en la barra lateral."""

    app_label: str
    label: str
    icon: str
    url: str
    order: int
    description: str = ""


@dataclass(frozen=True, slots=True)
class DashboardCard:
    """Tarjeta genérica del dashboard. El valor llega ya formateado por el módulo."""

    label: str
    value: str
    hint: str = ""
    icon: str = "circle"
    tone: str = "emerald"


class FinanceModuleConfig(AppConfig):
    """
    AppConfig base para módulos de la plataforma.

    Para que un módulo aparezca automáticamente en el menú basta con heredar de
    esta clase y definir ``module_label`` y ``module_url_name``. No hay que
    tocar ``core``: el context processor descubre los módulos instalados.
    """

    default_auto_field = "django.db.models.BigAutoField"

    module_label: str = ""
    module_icon: str = "layout-grid"
    module_url_name: str = ""
    module_order: int = 100
    module_description: str = ""

    def get_nav_item(self) -> NavItem | None:
        """Devuelve el elemento de menú o ``None`` si el módulo está incompleto."""
        if not self.module_label or not self.module_url_name:
            return None
        try:
            url = reverse(self.module_url_name)
        except NoReverseMatch:
            # La app puede estar instalada antes de incluir sus URLs.
            return None
        return NavItem(
            app_label=self.label,
            label=self.module_label,
            icon=self.module_icon,
            url=url,
            order=self.module_order,
            description=self.module_description,
        )

    def get_dashboard_cards(self, user: AbstractBaseUser) -> list[DashboardCard]:
        """Las tarjetas del dashboard son opcionales para cada módulo."""
        return []


def get_finance_modules() -> list[FinanceModuleConfig]:
    """Devuelve todos los módulos registrados ordenados por su prioridad."""
    modules = (
        config for config in apps.get_app_configs() if isinstance(config, FinanceModuleConfig)
    )
    return sorted(modules, key=lambda config: (config.module_order, config.module_label.lower()))
