"""Admin de ingresos con la reserva calculada."""

from django.contrib import admin

from apps.core.formatting import formatear_euros

from .models import Ingreso
from .services import calcular_reserva, obtener_porcentaje_reserva


@admin.register(Ingreso)
class IngresoAdmin(admin.ModelAdmin):
    list_display = ("fecha", "concepto", "usuario", "categoria", "importe", "reserva")
    list_filter = ("categoria", "fecha", "usuario")
    search_fields = ("concepto", "notas", "usuario__username", "usuario__email")
    date_hierarchy = "fecha"
    autocomplete_fields = ("usuario",)
    readonly_fields = ("creado", "actualizado", "reserva")
    fieldsets = (
        (None, {"fields": ("usuario", "fecha", "concepto", "importe", "categoria")}),
        ("Detalle", {"fields": ("notas", "reserva", "creado", "actualizado")}),
    )

    @admin.display(description="Reserva")
    def reserva(self, obj: Ingreso) -> str:
        porcentaje = obtener_porcentaje_reserva(obj.usuario)
        return formatear_euros(calcular_reserva(obj.importe, porcentaje))
