"""Rutas del módulo de gastos."""

from django.urls import path

from . import views

app_name = "gastos"

urlpatterns = [
    path("", views.DashboardView.as_view(), name="dashboard"),
    path("movimientos/", views.MovimientosView.as_view(), name="movimientos"),
    # Gastos fijos: plantillas y registros mensuales.
    path("fijos/", views.ListaGastosFijosView.as_view(), name="fijos"),
    path("fijos/nuevo/", views.CrearGastoFijoView.as_view(), name="fijo_crear"),
    path("fijos/<int:pk>/", views.DetalleGastoFijoView.as_view(), name="fijo_detalle"),
    path("fijos/<int:pk>/editar/", views.EditarGastoFijoView.as_view(), name="fijo_editar"),
    path(
        "fijos/<int:pk>/eliminar/",
        views.EliminarGastoFijoView.as_view(),
        name="fijo_eliminar",
    ),
    path(
        "fijos/<int:pk>/alternar/",
        views.AlternarGastoFijoView.as_view(),
        name="fijo_alternar",
    ),
    path(
        "fijos/registros/<int:pk>/editar/",
        views.EditarGastoFijoMensualView.as_view(),
        name="fijo_mensual_editar",
    ),
    path(
        "fijos/registros/<int:pk>/confirmar/",
        views.ConfirmarGastoFijoMensualView.as_view(),
        name="fijo_mensual_confirmar",
    ),
    # Gastos opcionales.
    path("opcionales/", views.ListaGastosOpcionalesView.as_view(), name="opcionales"),
    path("opcionales/nuevo/", views.CrearGastoOpcionalView.as_view(), name="opcional_crear"),
    path(
        "opcionales/<int:pk>/editar/",
        views.EditarGastoOpcionalView.as_view(),
        name="opcional_editar",
    ),
    path(
        "opcionales/<int:pk>/eliminar/",
        views.EliminarGastoOpcionalView.as_view(),
        name="opcional_eliminar",
    ),
    # Categorías.
    path("categorias/", views.ListaCategoriasView.as_view(), name="categorias"),
    path(
        "categorias/nueva/",
        views.CrearCategoriaView.as_view(),
        name="categoria_crear",
    ),
    path(
        "categorias/<int:pk>/editar/",
        views.EditarCategoriaView.as_view(),
        name="categoria_editar",
    ),
    path(
        "categorias/<int:pk>/eliminar/",
        views.EliminarCategoriaView.as_view(),
        name="categoria_eliminar",
    ),
]
