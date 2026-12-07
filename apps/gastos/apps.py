"""Configuración del módulo de gastos y registro automático en el menú."""

from typing import TYPE_CHECKING

from apps.core.modules import DashboardCard, FinanceModuleConfig

if TYPE_CHECKING:
    from django.contrib.auth.models import AbstractBaseUser


class GastosConfig(FinanceModuleConfig):
    name = "apps.gastos"
    verbose_name = "Gastos"

    module_label = "Gastos"
    module_icon = "receipt"
    module_url_name = "gastos:dashboard"
    module_order = 20
    module_description = "Controla tus gastos fijos y puntuales sin perder el detalle."

    def get_dashboard_cards(self, user: AbstractBaseUser) -> list[DashboardCard]:
        # Import local para no acoplar el arranque de Django a los modelos.
        from .presentation import tarjetas_dashboard

        return tarjetas_dashboard(user)
