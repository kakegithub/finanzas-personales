"""Categorías de gasto por defecto para los usuarios existentes."""

from django.db import migrations

CATEGORIAS = (
    ("Vivienda", "emerald"),
    ("Comunicaciones", "sky"),
    ("Transporte", "amber"),
    ("Alimentación", "rose"),
    ("Ocio", "violet"),
    ("Ropa", "rose"),
    ("Suscripciones", "violet"),
    ("Otros", "slate"),
)


def crear_categorias(apps, schema_editor):
    Usuario = apps.get_model("accounts", "Usuario")
    CategoriaGasto = apps.get_model("gastos", "CategoriaGasto")

    for usuario in Usuario.objects.all().iterator():
        if CategoriaGasto.objects.filter(usuario_id=usuario.pk).exists():
            continue
        CategoriaGasto.objects.bulk_create(
            [
                CategoriaGasto(
                    usuario_id=usuario.pk,
                    nombre=nombre,
                    color=color,
                    orden=orden,
                )
                for orden, (nombre, color) in enumerate(CATEGORIAS)
            ]
        )


def borrar_categorias(apps, schema_editor):
    """No se eliminan datos al revertir: la tabla se borra con la migración."""
    pass


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0001_initial"),
        ("gastos", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(crear_categorias, borrar_categorias),
    ]
