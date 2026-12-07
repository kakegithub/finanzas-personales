#!/usr/bin/env python
"""Utilidad de línea de comandos de Django para tareas administrativas."""

import os
import sys
from pathlib import Path


def main() -> None:
    """Ejecuta los comandos de Django con el entorno de desarrollo por defecto."""
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")

    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "No se pudo importar Django. ¿Está activado el entorno virtual y "
            "has instalado las dependencias con 'pip install -r requirements.txt'?"
        ) from exc

    # Permite ejecutar 'python manage.py' desde cualquier subdirectorio.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
