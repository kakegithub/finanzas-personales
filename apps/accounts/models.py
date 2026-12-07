"""Modelo de usuario personalizado.

Se define desde el primer día para poder añadir campos de perfil en el futuro
sin tener que migrar el modelo de usuario de Django, una operación costosa.
"""

from django.contrib.auth.models import AbstractUser
from django.db import models


class Usuario(AbstractUser):
    """Usuario de la plataforma. El acceso sigue siendo el estándar de Django."""

    email = models.EmailField("correo electrónico", unique=True)

    class Meta:
        verbose_name = "usuario"
        verbose_name_plural = "usuarios"
        ordering = ["username"]

    def __str__(self) -> str:
        return self.get_full_name() or self.username

    def clean(self) -> None:
        super().clean()
        self.email = self.email.strip().lower()

    def save(self, *args, **kwargs):
        # Normaliza el correo para que la restricción UNIQUE sea insensible a
        # mayúsculas incluso si se crea un usuario fuera de los formularios.
        self.email = self.email.strip().lower()
        super().save(*args, **kwargs)
