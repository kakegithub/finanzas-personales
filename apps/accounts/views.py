"""Vistas de registro, acceso y cierre de sesión."""

from __future__ import annotations

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import CreateView

from .forms import LoginForm, RegistroForm


class RegistroView(CreateView):
    """Crea la cuenta e inicia sesión automáticamente."""

    form_class = RegistroForm
    template_name = "accounts/registro.html"
    success_url = reverse_lazy("core:dashboard")

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect("core:dashboard")
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        response = super().form_valid(form)
        login(self.request, self.object)
        messages.success(
            self.request,
            "¡Bienvenido! Tu cuenta ya está lista para empezar a organizar tus finanzas.",
        )
        return response


class IniciarSesionView(LoginView):
    """Acceso con el sistema de autenticación de Django."""

    template_name = "accounts/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True

    def form_valid(self, form):
        messages.success(self.request, "Has iniciado sesión correctamente.")
        return super().form_valid(form)


class CerrarSesionView(LogoutView):
    """Cierre de sesión mediante POST (requisito de seguridad de Django)."""

    next_page = reverse_lazy("accounts:login")
