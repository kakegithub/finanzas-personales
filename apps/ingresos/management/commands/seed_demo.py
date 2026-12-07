"""Comando para cargar datos de ejemplo listos para probar la aplicación."""

from __future__ import annotations

import calendar
from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.core.services import obtener_ajustes
from apps.ingresos.models import Ingreso


class Command(BaseCommand):
    help = (
        "Crea el usuario demo con ingresos de ejemplo desde enero del año pasado "
        "hasta el mes actual, todos con importe 0,00 €. Restablece la contraseña "
        "del usuario indicado."
    )

    def add_arguments(self, parser) -> None:
        parser.add_argument("--usuario", default="demo", help="Nombre de usuario demo.")
        parser.add_argument(
            "--password",
            default="Demo12345!",
            help="Contraseña del usuario demo (se restablece en cada ejecución).",
        )
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Borra los ingresos existentes del usuario demo antes de sembrar.",
        )

    @transaction.atomic
    def handle(self, *args, **options) -> None:
        username: str = options["usuario"]
        password: str = options["password"]
        hoy = timezone.localdate()

        Usuario = get_user_model()
        usuario, creado = Usuario.objects.get_or_create(
            username=username,
            defaults={
                "email": f"{username}@finanzas.local",
                "first_name": "Demo",
            },
        )
        usuario.email = f"{username}@finanzas.local"
        usuario.first_name = usuario.first_name or "Demo"
        usuario.is_active = True
        usuario.set_password(password)
        usuario.save()

        ajustes = obtener_ajustes(usuario)
        ajustes.porcentaje_reserva = Decimal("10.00")
        ajustes.save(update_fields=["porcentaje_reserva", "actualizado"])

        borrados = 0
        if options["reset"]:
            borrados = Ingreso.objects.filter(usuario=usuario).delete()[0]

        self.creados = 0
        self.actualizados = 0
        anio, mes = hoy.year - 1, 1
        while (anio, mes) <= (hoy.year, hoy.month):
            self._sembrar_mes(usuario, anio, mes, hoy)
            if mes == 12:
                anio, mes = anio + 1, 1
            else:
                mes += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Datos demo cargados para '{username}' "
                f"({self.creados} creados, {self.actualizados} actualizados)."
            )
        )
        if options["reset"]:
            self.stdout.write(f"  Ingresos previos eliminados: {borrados}")
        if creado:
            self.stdout.write("  Usuario demo creado.")
        self.stdout.write(f"  Acceso: {username} / {password}")

    def _sembrar_mes(self, usuario, anio: int, mes: int, hoy: date) -> None:
        ultimo_dia = calendar.monthrange(anio, mes)[1]

        def fecha(dia: int) -> date:
            return date(anio, mes, min(dia, ultimo_dia))

        nomina = Decimal("0.00")
        filas = [
            (
                fecha(1),
                "Nómina",
                nomina,
                Ingreso.Categoria.NOMINA,
                "Nómina mensual (dato de ejemplo).",
            )
        ]

        if mes % 2 == 0:
            filas.append(
                (
                    fecha(3),
                    "Proyecto freelance",
                    Decimal("0.00"),
                    Ingreso.Categoria.FREELANCE,
                    "Diseño web para un cliente (dato de ejemplo).",
                )
            )
        if mes in (1, 4, 7, 10):
            filas.append(
                (
                    fecha(5),
                    "Ingreso extra",
                    Decimal("0.00"),
                    Ingreso.Categoria.EXTRA,
                    "Venta puntual (dato de ejemplo).",
                )
            )
        if mes in (3, 6, 9, 12):
            filas.append(
                (
                    fecha(8),
                    "Venta de segunda mano",
                    Decimal("0.00"),
                    Ingreso.Categoria.OTROS,
                    "Artículos que ya no usaba (dato de ejemplo).",
                )
            )

        for fecha_ingreso, concepto, importe, categoria, notas in filas:
            if fecha_ingreso > hoy:
                continue
            _, creado = Ingreso.objects.update_or_create(
                usuario=usuario,
                fecha=fecha_ingreso,
                concepto=concepto,
                defaults={
                    "importe": importe,
                    "categoria": categoria,
                    "notas": notas,
                },
            )
            if creado:
                self.creados += 1
            else:
                self.actualizados += 1
