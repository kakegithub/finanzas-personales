"""Datos de ejemplo del módulo de gastos."""

from __future__ import annotations

import calendar
from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.gastos.models import (
    CategoriaGasto,
    GastoFijo,
    GastoFijoMensual,
    GastoOpcional,
)
from apps.gastos.services import categorias_de_usuario

PLANTILLAS = (
    ("Alquiler", "Vivienda", Decimal("0.00"), "Alquiler mensual (dato de ejemplo)."),
    ("Teléfono", "Comunicaciones", Decimal("0.00"), "Tarifa móvil (dato de ejemplo)."),
    ("Internet", "Comunicaciones", Decimal("0.00"), "Fibra en casa (dato de ejemplo)."),
    ("Gimnasio", "Ocio", Decimal("0.00"), "Cuota mensual (dato de ejemplo)."),
    (
        "Suscripciones",
        "Suscripciones",
        Decimal("0.00"),
        "Plataformas de vídeo (dato de ejemplo).",
    ),
    (
        "Seguro del coche",
        "Transporte",
        Decimal("0.00"),
        "Seguro mensualizado (dato de ejemplo).",
    ),
)

OPCIONALES = (
    ("Supermercado", "Alimentación", Decimal("0.00")),
    ("Gasolina", "Transporte", Decimal("0.00")),
    ("Restaurante", "Ocio", Decimal("0.00")),
    ("Farmacia", "Otros", Decimal("0.00")),
    ("Ropa", "Ropa", Decimal("0.00")),
    ("Cine", "Ocio", Decimal("0.00")),
)


class Command(BaseCommand):
    help = (
        "Carga la estructura de gastos de ejemplo para el usuario indicado "
        "(categorías, plantillas fijas con histórico mensual y gastos opcionales) "
        "con todos los importes a 0,00 €."
    )

    def add_arguments(self, parser) -> None:
        parser.add_argument("--usuario", default="demo", help="Nombre de usuario demo.")
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Borra los gastos y categorías existentes del usuario antes de sembrar.",
        )

    @transaction.atomic
    def handle(self, *args, **options) -> None:
        username: str = options["usuario"]
        hoy = timezone.localdate()

        Usuario = get_user_model()
        usuario, creado = Usuario.objects.get_or_create(
            username=username,
            defaults={
                "email": f"{username}@finanzas.local",
                "first_name": "Demo",
            },
        )

        if options["reset"]:
            GastoOpcional.objects.filter(usuario=usuario).delete()
            GastoFijoMensual.objects.filter(gasto_fijo__usuario=usuario).delete()
            GastoFijo.objects.filter(usuario=usuario).delete()
            CategoriaGasto.objects.filter(usuario=usuario).delete()

        categorias = {categoria.nombre: categoria for categoria in categorias_de_usuario(usuario)}

        plantillas: dict[str, GastoFijo] = {}
        for nombre, categoria, estimado, notas in PLANTILLAS:
            plantilla, _ = GastoFijo.objects.update_or_create(
                usuario=usuario,
                nombre=nombre,
                defaults={
                    "categoria": categorias[categoria],
                    "importe_estimado": estimado,
                    "activo": True,
                    "notas": notas,
                },
            )
            plantillas[nombre] = plantilla

        self.creados = 0
        self.actualizados = 0
        anio, mes = hoy.year - 1, 1
        while (anio, mes) <= (hoy.year, hoy.month):
            self._sembrar_mes(usuario, categorias, plantillas, anio, mes, hoy)
            if mes == 12:
                anio, mes = anio + 1, 1
            else:
                mes += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Gastos demo cargados para '{username}' "
                f"({self.creados} creados, {self.actualizados} actualizados)."
            )
        )
        if creado:
            self.stdout.write("  Usuario demo creado.")

    def _sembrar_mes(self, usuario, categorias, plantillas, anio: int, mes: int, hoy: date) -> None:
        ultimo_dia = calendar.monthrange(anio, mes)[1]

        def fecha(dia: int) -> date:
            return date(anio, mes, min(dia, ultimo_dia))

        for plantilla in plantillas.values():
            _, creado = GastoFijoMensual.objects.update_or_create(
                gasto_fijo=plantilla,
                anio=anio,
                mes=mes,
                defaults={
                    "importe": Decimal("0.00"),
                    # El mes en curso queda pendiente para probar la confirmación.
                    "confirmado": (anio, mes) != (hoy.year, hoy.month),
                    "notas": "",
                },
            )
            if creado:
                self.creados += 1
            else:
                self.actualizados += 1

        for indice, (concepto, categoria, importe) in enumerate(OPCIONALES):
            fecha_gasto = fecha(3 + indice * 4)
            if fecha_gasto > hoy:
                continue
            _, creado = GastoOpcional.objects.update_or_create(
                usuario=usuario,
                fecha=fecha_gasto,
                concepto=concepto,
                defaults={
                    "importe": importe,
                    "categoria": categorias[categoria],
                    "notas": "Gasto puntual (dato de ejemplo).",
                },
            )
            if creado:
                self.creados += 1
            else:
                self.actualizados += 1
