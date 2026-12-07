"""Rutas del núcleo."""

from django.urls import path

from . import views

app_name = "core"

urlpatterns = [
    path("", views.DashboardView.as_view(), name="dashboard"),
    path("ajustes/", views.AjustesView.as_view(), name="ajustes"),
]
