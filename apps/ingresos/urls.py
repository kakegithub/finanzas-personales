"""Rutas del módulo de ingresos."""

from django.urls import path

from . import views

app_name = "ingresos"

urlpatterns = [
    path("", views.DashboardView.as_view(), name="dashboard"),
    path("listado/", views.ListaIngresosView.as_view(), name="lista"),
    path("nuevo/", views.CrearIngresoView.as_view(), name="crear"),
    path("<int:pk>/editar/", views.EditarIngresoView.as_view(), name="editar"),
    path("<int:pk>/eliminar/", views.EliminarIngresoView.as_view(), name="eliminar"),
]
