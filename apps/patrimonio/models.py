"""Modelos del módulo de patrimonio."""

from __future__ import annotations

from decimal import Decimal

from django.conf import settings
from django.db import models
from django.db.models import Q

from apps.core.formatting import cuantizar, formatear_euros


class TipoActivo(models.Model):
    """Tipo de cuenta o inversión, gestionado de forma independiente por usuario."""

    class Bloque(models.TextChoices):
        EFECTIVO = "efectivo", "Efectivo y cuentas bancarias"
        INVERSION = "inversión", "Inversiones"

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
        related_name="tipos_activo",
        verbose_name="usuario",
    )
    nombre = models.CharField("nombre", max_length=80)
    color = models.CharField(
        "color",
        max_length=20,
        choices=Color.choices,
        default=Color.SLATE,
    )
    bloque = models.CharField(
        "bloque",
        max_length=20,
        choices=Bloque.choices,
        default=Bloque.EFECTIVO,
    )
    orden = models.PositiveSmallIntegerField("orden", default=0)
    creado = models.DateTimeField("fecha de creación", auto_now_add=True)

    class Meta:
        verbose_name = "tipo de activo"
        verbose_name_plural = "tipos de activo"
        ordering = ["bloque", "orden", "nombre"]
        unique_together = ["usuario", "nombre"]

    def __str__(self) -> str:
        return self.nombre

    @property
    def color_hex(self) -> str:
        """Color hexadecimal para los gráficos."""
        return {
            self.Color.EMERALD: "#10b981",
            self.Color.AMBER: "#f59e0b",
            self.Color.SKY: "#0ea5e9",
            self.Color.VIOLET: "#8b5cf6",
            self.Color.ROSE: "#f43f5e",
            self.Color.SLATE: "#64748b",
        }.get(self.color, "#64748b")


class Activo(models.Model):
    """Cuenta bancaria, efectivo o inversión perteneciente a un usuario."""

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="activos",
        verbose_name="usuario",
    )
    nombre = models.CharField("nombre", max_length=120)
    tipo = models.ForeignKey(
        TipoActivo,
        on_delete=models.PROTECT,
        related_name="activos",
        verbose_name="tipo",
    )
    bloque = models.CharField(
        "bloque",
        max_length=20,
        choices=TipoActivo.Bloque.choices,
        default=TipoActivo.Bloque.EFECTIVO,
    )
    entidad_plataforma = models.CharField(
        "entidad o plataforma",
        max_length=120,
        blank=True,
        help_text="Banco, exchange, bróker, etc. (opcional).",
    )
    notas = models.TextField("notas", blank=True)
    activo = models.BooleanField(
        "activo",
        default=True,
        help_text="Al archivarlo se conserva su historial, pero se excluye de los totales.",
    )
    archivado_en = models.DateField(
        "fecha de archivo",
        null=True,
        blank=True,
        editable=False,
    )
    importe_actual = models.DecimalField(
        "valor actual (EUR)",
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Último valor introducido manualmente.",
    )
    importe_invertido = models.DecimalField(
        "importe invertido (EUR)",
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Total aportado. Solo se usa para calcular ganancias en inversiones.",
    )
    cantidad = models.DecimalField(
        "cantidad",
        max_digits=15,
        decimal_places=8,
        null=True,
        blank=True,
        help_text="Cantidad de criptomonedas, acciones o participaciones (opcional).",
    )
    creado = models.DateTimeField("fecha de creación", auto_now_add=True)
    actualizado = models.DateTimeField("última actualización", auto_now=True)

    class Meta:
        verbose_name = "activo"
        verbose_name_plural = "activos"
        ordering = ["bloque", "nombre"]
        constraints = [
            models.CheckConstraint(
                condition=Q(importe_actual__gte=0),
                name="activo_importe_actual_no_negativo",
            ),
            models.CheckConstraint(
                condition=Q(importe_invertido__isnull=True) | Q(importe_invertido__gte=0),
                name="activo_importe_invertido_no_negativo",
            ),
            models.CheckConstraint(
                condition=Q(cantidad__isnull=True) | Q(cantidad__gte=0),
                name="activo_cantidad_no_negativa",
            ),
        ]

    def __str__(self) -> str:
        return self.nombre

    @property
    def es_inversion(self) -> bool:
        return self.bloque == TipoActivo.Bloque.INVERSION

    @property
    def ganancia_eur(self) -> Decimal | None:
        """Ganancia o pérdida en euros; ``None`` si no se indicó lo invertido."""
        if not self.es_inversion or self.importe_invertido is None:
            return None
        return cuantizar(self.importe_actual - self.importe_invertido)

    @property
    def ganancia_porcentaje(self) -> Decimal | None:
        """Ganancia o pérdida porcentual; ``None`` si no puede calcularse."""
        if not self.es_inversion or self.importe_invertido is None or self.importe_invertido == 0:
            return None
        diferencia = self.importe_actual - self.importe_invertido
        return cuantizar(diferencia * Decimal("100") / self.importe_invertido)

    @property
    def ultimo_historial(self) -> HistorialValor | None:
        return self.historial.order_by("-fecha", "-creado").first()


class HistorialValor(models.Model):
    """Valor de un activo en una fecha; cada actualización añade un registro."""

    activo = models.ForeignKey(
        Activo,
        on_delete=models.CASCADE,
        related_name="historial",
        verbose_name="activo",
    )
    fecha = models.DateField("fecha")
    valor = models.DecimalField("valor (EUR)", max_digits=12, decimal_places=2)
    creado = models.DateTimeField("fecha de creación", auto_now_add=True)

    class Meta:
        verbose_name = "historial de valor"
        verbose_name_plural = "historiales de valor"
        ordering = ["-fecha", "-creado"]
        constraints = [
            models.CheckConstraint(
                condition=Q(valor__gte=0),
                name="historial_valor_no_negativo",
            )
        ]

    def __str__(self) -> str:
        return f"{self.activo.nombre} · {self.fecha:%d/%m/%Y} · {formatear_euros(self.valor)}"
