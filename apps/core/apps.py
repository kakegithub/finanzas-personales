"""Configuración del módulo núcleo."""

from apps.core.modules import FinanceModuleConfig


class CoreConfig(FinanceModuleConfig):
    name = "apps.core"
    verbose_name = "Núcleo"

    module_label = "Panel"
    module_icon = "layout-dashboard"
    module_url_name = "core:dashboard"
    module_order = 0
    module_description = "Una vista global de tu situación financiera."
