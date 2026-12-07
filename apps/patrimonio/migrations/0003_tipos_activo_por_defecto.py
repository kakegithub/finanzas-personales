"""Tipos de activo iniciales para los usuarios existentes."""

from django.db import migrations

TIPOS = (
    ("Cuenta bancaria", "efectivo", "emerald"),
    ("Efectivo", "efectivo", "amber"),
    ("Criptomoneda", "inversión", "violet"),
    ("Acciones", "inversión", "sky"),
    ("Fondo/ETF", "inversión", "emerald"),
    ("Otros", "inversión", "rose"),
)


def crear_tipos(apps, schema_editor):
    Usuario = apps.get_model("accounts", "Usuario")
    TipoActivo = apps.get_model("patrimonio", "TipoActivo")

    for usuario in Usuario.objects.all().iterator():
        if TipoActivo.objects.filter(usuario_id=usuario.pk).exists():
            continue
        TipoActivo.objects.bulk_create(
            [
                TipoActivo(
                    usuario_id=usuario.pk,
                    nombre=nombre,
                    bloque=bloque,
                    color=color,
                    orden=orden,
                )
                for orden, (nombre, bloque, color) in enumerate(TIPOS)
            ]
        )


def borrar_tipos(apps, schema_editor):
    """No se borran datos de usuario al revertir esta migración de datos."""


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0001_initial"),
        ("patrimonio", "0002_alter_activo_options_and_more"),
    ]

    operations = [
        migrations.RunPython(crear_tipos, borrar_tipos),
    ]
