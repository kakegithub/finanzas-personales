"""Carga datos iniciales de ejemplo para el módulo de patrimonio."""

from __future__ import annotations

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.patrimonio.constants import TIPO_ACTIVO_DEFECTO, crear_tipos_activo_por_defecto
from apps.patrimonio.models import Activo, HistorialValor, TipoActivo

EJEMPLOS = (
    ("Cajamar", "Cuenta bancaria", "Cajamar"),
    ("Trade Republic", "Cuenta bancaria", "Trade Republic"),
    ("Efectivo en mano", "Efectivo", ""),
    ("Otra cuenta", "Cuenta bancaria", ""),
    ("Bitcoin", "Criptomoneda", ""),
    ("Acciones", "Acciones", ""),
    ("Fondo/ETF", "Fondo/ETF", ""),
    ("Otras criptomonedas", "Criptomoneda", ""),
)


class Command(BaseCommand):
    help = "Crea ocho cuentas/activos de ejemplo a 0,00 € para un usuario."

    def add_arguments(self, parser) -> None:
        parser.add_argument("--usuario", default="demo", help="Nombre de usuario.")
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Elimina antes los activos y tipos de patrimonio del usuario.",
        )

    @transaction.atomic
    def handle(self, *args, **options) -> None:
        username = options["usuario"]
        usuario_model = get_user_model()
        usuario, creado = usuario_model.objects.get_or_create(
            username=username,
            defaults={"email": f"{username}@finanzas.local", "first_name": "Demo"},
        )
        if creado:
            usuario.set_unusable_password()
            usuario.save(update_fields=["password"])

        if options["reset"]:
            Activo.objects.filter(usuario=usuario).delete()
            TipoActivo.objects.filter(usuario=usuario).delete()

        crear_tipos_activo_por_defecto(usuario)
        for orden, (nombre, bloque, color) in enumerate(TIPO_ACTIVO_DEFECTO):
            TipoActivo.objects.get_or_create(
                usuario=usuario,
                nombre=nombre,
                defaults={"bloque": bloque, "color": color, "orden": orden},
            )
        tipos = {tipo.nombre: tipo for tipo in TipoActivo.objects.filter(usuario=usuario)}
        creados = 0
        for nombre, tipo_nombre, entidad in EJEMPLOS:
            tipo = tipos[tipo_nombre]
            _, fue_creado = Activo.objects.get_or_create(
                usuario=usuario,
                nombre=nombre,
                defaults={
                    "tipo": tipo,
                    "bloque": tipo.bloque,
                    "entidad_plataforma": entidad,
                    "importe_actual": Decimal("0.00"),
                },
            )
            creados += int(fue_creado)

        for activo in Activo.objects.filter(usuario=usuario):
            if not activo.historial.exists():
                HistorialValor.objects.create(
                    activo=activo,
                    fecha=timezone.localdate(),
                    valor=activo.importe_actual,
                )

        self.stdout.write(
            self.style.SUCCESS(
                f"Patrimonio preparado para «{username}»: {creados} activos nuevos, "
                f"{len(EJEMPLOS)} disponibles con valores iniciales de 0,00 €."
            )
        )
