"""Rutas del módulo de patrimonio."""

from django.urls import path

from . import views

app_name = "patrimonio"

urlpatterns = [
    path("", views.DashboardPatrimonioView.as_view(), name="dashboard"),
    path("activos/", views.ListaActivosView.as_view(), name="activos"),
    path("activos/nuevo/", views.CrearActivoView.as_view(), name="activo_crear"),
    path("activos/<int:pk>/", views.DetalleActivoView.as_view(), name="activo_detalle"),
    path("activos/<int:pk>/editar/", views.EditarActivoView.as_view(), name="activo_editar"),
    path("activos/<int:pk>/alternar/", views.AlternarActivoView.as_view(), name="activo_alternar"),
    path(
        "activos/<int:pk>/eliminar/",
        views.EliminarActivoView.as_view(),
        name="activo_eliminar",
    ),
    path("actualizar-saldos/", views.QuickUpdateValoresView.as_view(), name="quick_update"),
    path("tipos/", views.ListaTiposActivoView.as_view(), name="tipos"),
    path("tipos/nuevo/", views.CrearTipoActivoView.as_view(), name="tipo_crear"),
    path("tipos/<int:pk>/editar/", views.EditarTipoActivoView.as_view(), name="tipo_editar"),
    path("tipos/<int:pk>/eliminar/", views.EliminarTipoActivoView.as_view(), name="tipo_eliminar"),
]
