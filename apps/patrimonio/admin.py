"""Admin del módulo de patrimonio."""

from django.contrib import admin
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.html import format_html

from apps.core.formatting import formatear_euros

from .models import Activo, HistorialValor, TipoActivo
from .services import actualizar_valor_activo


@admin.register(TipoActivo)
class TipoActivoAdmin(admin.ModelAdmin):
    """Administración de tipos de activo."""

    list_display = ("nombre", "bloque", "color_hex_badge", "usuario_resumen")
    list_filter = ("bloque", "color")
    search_fields = ("nombre", "usuario__username")
    raw_id_fields = ("usuario",)
    list_select_related = ("usuario",)

    @transaction.atomic
    def save_model(self, request, obj, form, change):
        bloque_anterior = None
        if change:
            bloque_anterior = (
                TipoActivo.objects.filter(pk=obj.pk).values_list("bloque", flat=True).first()
            )
            if (
                bloque_anterior != obj.bloque
                and obj.bloque == TipoActivo.Bloque.EFECTIVO
                and obj.activos.filter(importe_invertido__isnull=False).exists()
            ):
                raise ValidationError(
                    "Hay activos con importe invertido. Retíralo antes de moverlos a efectivo."
                )
        super().save_model(request, obj, form, change)
        if bloque_anterior != obj.bloque:
            obj.activos.update(bloque=obj.bloque)

    def color_hex_badge(self, obj):
        """Muestra un badge con el color del tipo."""
        return format_html(
            '<span style="background:{};color:white;padding:2px 8px;border-radius:3px;">{}</span>',
            obj.color_hex,
            obj.get_color_display(),
        )

    color_hex_badge.short_description = "Color"

    def usuario_resumen(self, obj):
        """Muestra el usuario de forma resumida."""
        return obj.usuario.username[:15]

    usuario_resumen.short_description = "Usuario"
    usuario_resumen.admin_order_field = "usuario__username"


@admin.register(Activo)
class ActivoAdmin(admin.ModelAdmin):
    """Administración de cuentas y activos."""

    list_display = (
        "nombre",
        "tipo_nombre",
        "bloque_badge",
        "importe_actual_eur",
        "activo_badge",
        "usuario_resumen",
    )
    list_filter = ("bloque", "activo", "tipo__bloque")
    search_fields = ("nombre", "tipo__nombre", "usuario__username")
    raw_id_fields = ("usuario", "tipo")
    readonly_fields = ("creado", "actualizado", "archivado_en")
    list_select_related = ("tipo", "usuario")

    @transaction.atomic
    def save_model(self, request, obj, form, change):
        anterior = None
        if change:
            anterior = Activo.objects.filter(pk=obj.pk)
            anterior = anterior.values("importe_actual", "activo").first()
        if anterior and anterior["activo"] != obj.activo:
            obj.archivado_en = None if obj.activo else timezone.localdate()
        elif not change and not obj.activo and obj.archivado_en is None:
            obj.archivado_en = timezone.localdate()

        super().save_model(request, obj, form, change)
        if not change or anterior["importe_actual"] != obj.importe_actual:
            actualizar_valor_activo(obj, obj.importe_actual, usuario=obj.usuario)

    def tipo_nombre(self, obj):
        """Nombre del tipo de activo."""
        return obj.tipo.nombre if obj.tipo else "-"

    tipo_nombre.short_description = "Tipo"
    tipo_nombre.admin_order_field = "tipo__nombre"

    def bloque_badge(self, obj):
        """Badge coloreado según bloque."""
        color = "#10b981" if obj.bloque == "efectivo" else "#8b5cf6"  # emerald / violet
        return format_html(
            '<span style="background:{};color:white;padding:2px 8px;border-radius:3px;">{}</span>',
            color,
            obj.get_bloque_display(),
        )

    bloque_badge.short_description = "Bloque"
    bloque_badge.admin_order_field = "bloque"

    def importe_actual_eur(self, obj):
        """Importe actual formateado en EUR."""
        return formatear_euros(obj.importe_actual) if obj.importe_actual is not None else "—"

    importe_actual_eur.short_description = "Valor actual"
    importe_actual_eur.admin_order_field = "importe_actual"

    def activo_badge(self, obj):
        """Badge verde/gris según activo/archivado."""
        color = "#10b981" if obj.activo else "#64748b"  # emerald / slate
        label = "Activo" if obj.activo else "Archivado"
        return format_html(
            '<span style="background:{};color:white;padding:2px 8px;border-radius:3px;">{}</span>',
            color,
            label,
        )

    activo_badge.short_description = "Estado"

    def usuario_resumen(self, obj):
        """Usuario resumido."""
        return obj.usuario.username[:15]

    usuario_resumen.short_description = "Usuario"
    usuario_resumen.admin_order_field = "usuario__username"


@admin.register(HistorialValor)
class HistorialValorAdmin(admin.ModelAdmin):
    """Administración del historial de valores."""

    list_display = ("activo_nombre", "fecha", "valor_eur", "creado")
    list_filter = ("fecha",)
    search_fields = ("activo__nombre", "activo__usuario__username")
    raw_id_fields = ("activo",)
    list_select_related = ("activo",)

    def activo_nombre(self, obj):
        """Nombre del activo asociado."""
        return obj.activo.nombre

    activo_nombre.short_description = "Activo"
    activo_nombre.admin_order_field = "activo__nombre"

    def valor_eur(self, obj):
        """Valor formateado en EUR."""
        return formatear_euros(obj.valor) if obj.valor is not None else "—"

    valor_eur.short_description = "Valor"
    valor_eur.admin_order_field = "valor"
