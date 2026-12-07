"""Modelo de ingresos."""

from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone


class Ingreso(models.Model):
    """Un ingreso puntual del usuario."""

    class Categoria(models.TextChoices):
        NOMINA = "nomina", "Nómina"
        EXTRA = "extra", "Extra"
        FREELANCE = "freelance", "Freelance"
        OTROS = "otros", "Otros"

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="ingresos",
        verbose_name="usuario",
    )
    fecha = models.DateField("fecha", default=timezone.localdate)
    concepto = models.CharField("concepto", max_length=120)
    importe = models.DecimalField(
        "importe",
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
        help_text="Importe bruto del ingreso, en euros.",
    )
    categoria = models.CharField(
        "categoría",
        max_length=20,
        choices=Categoria.choices,
        default=Categoria.NOMINA,
    )
    notas = models.TextField("notas", blank=True)
    creado = models.DateTimeField("fecha de creación", auto_now_add=True)
    actualizado = models.DateTimeField("última actualización", auto_now=True)

    class Meta:
        verbose_name = "ingreso"
        verbose_name_plural = "ingresos"
        ordering = ["-fecha", "-creado"]
        indexes = [
            models.Index(fields=["usuario", "-fecha"], name="ingreso_usuario_fecha_idx"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(importe__gte=0),
                name="ingreso_importe_no_negativo",
            )
        ]

    def __str__(self) -> str:
        return f"{self.concepto} · {self.fecha:%d/%m/%Y}"
