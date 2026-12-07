"""Punto de entrada de las rutas del proyecto."""

from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "Finanzas · Administración"
admin.site.site_title = "Finanzas"
admin.site.index_title = "Panel de administración"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("apps.accounts.urls")),
    path("ingresos/", include("apps.ingresos.urls")),
    path("gastos/", include("apps.gastos.urls")),
    path("patrimonio/", include("apps.patrimonio.urls")),
    path("", include("apps.core.urls")),
]
