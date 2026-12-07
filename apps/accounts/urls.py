"""Rutas de la app de cuentas."""

from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("registro/", views.RegistroView.as_view(), name="registro"),
    path("login/", views.IniciarSesionView.as_view(), name="login"),
    path("logout/", views.CerrarSesionView.as_view(), name="logout"),
]
