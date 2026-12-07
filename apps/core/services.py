"""Servicios del núcleo."""

from __future__ import annotations

from django.contrib.auth.models import AbstractBaseUser

from .models import AjustesUsuario


def obtener_ajustes(usuario: AbstractBaseUser) -> AjustesUsuario:
    """
    Devuelve los ajustes del usuario creándolos con los valores por defecto.

    El ``get_or_create`` es atómico a nivel de base de datos gracias a la
    restricción UNIQUE del OneToOne, por lo que es seguro ante peticiones
    concurrentes.
    """
    ajustes, _ = AjustesUsuario.objects.get_or_create(usuario=usuario)
    return ajustes
