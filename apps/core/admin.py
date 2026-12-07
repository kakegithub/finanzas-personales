"""Registro de modelos del núcleo en el admin."""

from django.contrib import admin

from .models import AjustesUsuario


@admin.register(AjustesUsuario)
class AjustesUsuarioAdmin(admin.ModelAdmin):
    list_display = ("usuario", "porcentaje_reserva", "actualizado")
    search_fields = ("usuario__username", "usuario__email")
    readonly_fields = ("creado", "actualizado")
