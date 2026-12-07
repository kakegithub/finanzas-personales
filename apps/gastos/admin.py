"""Admin del módulo de gastos."""

from django.contrib import admin

from .models import CategoriaGasto, GastoFijo, GastoFijoMensual, GastoOpcional


@admin.register(CategoriaGasto)
class CategoriaGastoAdmin(admin.ModelAdmin):
    list_display = ("nombre", "usuario", "color", "orden")
    list_filter = ("color",)
    search_fields = ("nombre", "usuario__username", "usuario__email")
    autocomplete_fields = ("usuario",)
    ordering = ("usuario", "orden", "nombre")


@admin.register(GastoFijo)
class GastoFijoAdmin(admin.ModelAdmin):
    list_display = ("nombre", "usuario", "categoria", "importe_estimado", "activo")
    list_filter = ("activo", "categoria")
    search_fields = ("nombre", "notas", "usuario__username", "usuario__email")
    autocomplete_fields = ("usuario", "categoria")
    readonly_fields = ("creado", "actualizado")
    fieldsets = (
        (None, {"fields": ("usuario", "nombre", "categoria", "importe_estimado", "activo")}),
        ("Detalle", {"fields": ("notas", "creado", "actualizado")}),
    )


@admin.register(GastoFijoMensual)
class GastoFijoMensualAdmin(admin.ModelAdmin):
    list_display = ("gasto_fijo", "anio", "mes", "importe", "confirmado")
    list_filter = ("confirmado", "anio", "mes")
    search_fields = (
        "gasto_fijo__nombre",
        "gasto_fijo__usuario__username",
        "gasto_fijo__usuario__email",
    )
    autocomplete_fields = ("gasto_fijo",)
    readonly_fields = ("creado", "actualizado")
    fieldsets = (
        (None, {"fields": ("gasto_fijo", "anio", "mes", "importe", "confirmado")}),
        ("Detalle", {"fields": ("notas", "creado", "actualizado")}),
    )


@admin.register(GastoOpcional)
class GastoOpcionalAdmin(admin.ModelAdmin):
    list_display = ("fecha", "concepto", "usuario", "categoria", "importe")
    list_filter = ("categoria", "fecha", "usuario")
    search_fields = ("concepto", "notas", "usuario__username", "usuario__email")
    date_hierarchy = "fecha"
    autocomplete_fields = ("usuario", "categoria")
    readonly_fields = ("creado", "actualizado")
