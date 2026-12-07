"""Modelos compartidos por toda la plataforma."""

from decimal import Decimal

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q


class AjustesUsuario(models.Model):
    """
    Preferencias transversales del usuario.

    Se crean de forma perezosa mediante ``apps.core.services.obtener_ajustes``
    para no depender de señales ni de que el registro se complete en un orden
    concreto.
    """

    usuario = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="ajustes",
        verbose_name="usuario",
    )
    porcentaje_reserva = models.DecimalField(
        "porcentaje de reserva",
        max_digits=5,
        decimal_places=2,
        default=Decimal("10.00"),
        validators=[
            MinValueValidator(Decimal("0.00")),
            MaxValueValidator(Decimal("100.00")),
        ],
        help_text="Porcentaje de cada ingreso que quieres apartar. Por defecto, el 10 %.",
    )
    creado = models.DateTimeField("fecha de creación", auto_now_add=True)
    actualizado = models.DateTimeField("última actualización", auto_now=True)

    class Meta:
        verbose_name = "ajustes de usuario"
        verbose_name_plural = "ajustes de usuario"
        constraints = [
            models.CheckConstraint(
                condition=Q(porcentaje_reserva__gte=0) & Q(porcentaje_reserva__lte=100),
                name="ajustes_reserva_entre_0_y_100",
            )
        ]

    def __str__(self) -> str:
        return f"Ajustes de {self.usuario}"
