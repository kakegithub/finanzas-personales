"""Modelos del módulo de gastos.

El módulo distingue tres piezas:

- ``CategoriaGasto``: clasificación propia de cada usuario.
- ``GastoFijo``: plantilla de un gasto recurrente (alquiler, teléfono...).
- ``GastoFijoMensual``: importe real de esa plantilla en un mes concreto.
- ``GastoOpcional``: gasto puntual que no se repite todos los meses.
"""

from decimal import Decimal

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone


class CategoriaGasto(models.Model):
    """Categoría de gasto gestionable por el usuario."""

    class Color(models.TextChoices):
        EMERALD = "emerald", "Esmeralda"
        AMBER = "amber", "Ámbar"
        SKY = "sky", "Cielo"
        VIOLET = "violet", "Violeta"
        ROSE = "rose", "Rosa"
        SLATE = "slate", "Gris"

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="categorias_gasto",
        verbose_name="usuario",
    )
    nombre = models.CharField("nombre", max_length=80)
    color = models.CharField(
        "color",
        max_length=20,
        choices=Color.choices,
        default=Color.SLATE,
    )
    orden = models.PositiveSmallIntegerField("orden", default=0)
    creado = models.DateTimeField("fecha de creación", auto_now_add=True)

    class Meta:
        verbose_name = "categoría de gasto"
        verbose_name_plural = "categorías de gasto"
        ordering = ["orden", "nombre"]
        constraints = [
            models.UniqueConstraint(
                fields=["usuario", "nombre"],
                name="categoria_gasto_unica_por_usuario",
            )
        ]

    def __str__(self) -> str:
        return self.nombre

    @property
    def color_hex(self) -> str:
        """Color hexadecimal para gráficos y detalles visuales."""
        return {
            self.Color.EMERALD: "#10b981",
            self.Color.AMBER: "#f59e0b",
            self.Color.SKY: "#0ea5e9",
            self.Color.VIOLET: "#8b5cf6",
            self.Color.ROSE: "#f43f5e",
            self.Color.SLATE: "#64748b",
        }.get(self.color, "#64748b")


class GastoFijo(models.Model):
    """Plantilla de un gasto recurrente todos los meses."""

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="gastos_fijos",
        verbose_name="usuario",
    )
    nombre = models.CharField("nombre", max_length=120)
    categoria = models.ForeignKey(
        CategoriaGasto,
        on_delete=models.PROTECT,
        related_name="gastos_fijos",
        verbose_name="categoría",
    )
    importe_estimado = models.DecimalField(
        "importe estimado",
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal("0.00"))],
        help_text="Importe habitual orientativo. Puede variar cada mes.",
    )
    activo = models.BooleanField(
        "activo",
        default=True,
        help_text="Si lo desactivas deja de generarse, pero conserva su histórico.",
    )
    notas = models.TextField("notas", blank=True)
    creado = models.DateTimeField("fecha de creación", auto_now_add=True)
    actualizado = models.DateTimeField("última actualización", auto_now=True)

    class Meta:
        verbose_name = "gasto fijo"
        verbose_name_plural = "gastos fijos"
        ordering = ["nombre"]
        constraints = [
            models.UniqueConstraint(
                fields=["usuario", "nombre"],
                name="gasto_fijo_unico_por_usuario",
            ),
            models.CheckConstraint(
                condition=Q(importe_estimado__isnull=True) | Q(importe_estimado__gte=0),
                name="gasto_fijo_estimado_no_negativo",
            ),
        ]

    def __str__(self) -> str:
        return self.nombre


class GastoFijoMensual(models.Model):
    """Importe real de un gasto fijo en un mes concreto."""

    gasto_fijo = models.ForeignKey(
        GastoFijo,
        on_delete=models.CASCADE,
        related_name="registros",
        verbose_name="gasto fijo",
    )
    anio = models.PositiveSmallIntegerField("año")
    mes = models.PositiveSmallIntegerField(
        "mes",
        validators=[MinValueValidator(1), MaxValueValidator(12)],
    )
    importe = models.DecimalField(
        "importe real",
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    confirmado = models.BooleanField(
        "confirmado",
        default=False,
        help_text="Marca si ya has revisado el importe real de este mes.",
    )
    notas = models.TextField("notas", blank=True)
    creado = models.DateTimeField("fecha de creación", auto_now_add=True)
    actualizado = models.DateTimeField("última actualización", auto_now=True)

    class Meta:
        verbose_name = "gasto fijo mensual"
        verbose_name_plural = "gastos fijos mensuales"
        ordering = ["-anio", "-mes", "gasto_fijo__nombre"]
        constraints = [
            models.UniqueConstraint(
                fields=["gasto_fijo", "anio", "mes"],
                name="gasto_fijo_mensual_unico",
            ),
            models.CheckConstraint(
                condition=Q(mes__gte=1) & Q(mes__lte=12),
                name="gasto_fijo_mensual_mes_valido",
            ),
            models.CheckConstraint(
                condition=Q(importe__gte=0),
                name="gasto_fijo_mensual_importe_no_negativo",
            ),
        ]
        indexes = [
            models.Index(
                fields=["anio", "mes"],
                name="gasto_fijo_mensual_periodo_idx",
            )
        ]

    def __str__(self) -> str:
        return f"{self.gasto_fijo.nombre} · {self.mes:02d}/{self.anio}"

    @property
    def etiqueta_estado(self) -> str:
        return "Confirmado" if self.confirmado else "Pendiente"


class GastoOpcional(models.Model):
    """Gasto puntual que no se repite todos los meses."""

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="gastos_opcionales",
        verbose_name="usuario",
    )
    fecha = models.DateField("fecha", default=timezone.localdate)
    concepto = models.CharField("concepto", max_length=120)
    importe = models.DecimalField(
        "importe",
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
        help_text="Importe del gasto, en euros.",
    )
    categoria = models.ForeignKey(
        CategoriaGasto,
        on_delete=models.PROTECT,
        related_name="gastos_opcionales",
        verbose_name="categoría",
    )
    notas = models.TextField("notas", blank=True)
    creado = models.DateTimeField("fecha de creación", auto_now_add=True)
    actualizado = models.DateTimeField("última actualización", auto_now=True)

    class Meta:
        verbose_name = "gasto opcional"
        verbose_name_plural = "gastos opcionales"
        ordering = ["-fecha", "-creado"]
        constraints = [
            models.CheckConstraint(
                condition=Q(importe__gte=0),
                name="gasto_opcional_importe_no_negativo",
            )
        ]
        indexes = [
            models.Index(
                fields=["usuario", "-fecha"],
                name="gasto_opc_usuario_fecha_idx",
            )
        ]

    def __str__(self) -> str:
        return f"{self.concepto} · {self.fecha:%d/%m/%Y}"
