"""Configuración del módulo de ingresos y registro automático en el menú."""

from typing import TYPE_CHECKING

from django.utils import timezone

from apps.core.modules import DashboardCard, FinanceModuleConfig

if TYPE_CHECKING:
    from django.contrib.auth.models import AbstractBaseUser


class IngresosConfig(FinanceModuleConfig):
    name = "apps.ingresos"
    verbose_name = "Ingresos"

    module_label = "Ingresos"
    module_icon = "wallet"
    module_url_name = "ingresos:dashboard"
    module_order = 10
    module_description = "Registra lo que ganas y aparta automáticamente tu reserva."

    def get_dashboard_cards(self, user: AbstractBaseUser) -> list[DashboardCard]:
        # Import local para no acoplar el arranque de Django a los modelos.
        from .presentation import tarjetas_resumen

        hoy = timezone.localdate()
        return tarjetas_resumen(user, hoy.year, hoy.month)
