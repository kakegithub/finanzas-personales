"""Configuración del módulo de patrimonio y registro automático en el menú."""

from typing import TYPE_CHECKING

from apps.core.modules import DashboardCard, FinanceModuleConfig

if TYPE_CHECKING:
    from django.contrib.auth.models import AbstractBaseUser


class PatrimonioConfig(FinanceModuleConfig):
    name = "apps.patrimonio"
    verbose_name = "Patrimonio"

    module_label = "Patrimonio"
    module_icon = "landmark"
    module_url_name = "patrimonio:dashboard"
    module_order = 30
    module_description = "Consulta tus cuentas, efectivo e inversiones en un solo lugar."

    def get_dashboard_cards(self, user: AbstractBaseUser) -> list[DashboardCard]:
        # Import local para no acoplar el arranque de Django a los modelos.
        from .presentation import tarjeta_patrimonio_total

        return [tarjeta_patrimonio_total(user)]
