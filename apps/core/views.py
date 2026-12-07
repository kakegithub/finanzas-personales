"""Vistas del núcleo: dashboard y ajustes."""

from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from django.views.generic import TemplateView, UpdateView

from .forms import AjustesUsuarioForm
from .modules import get_finance_modules
from .services import obtener_ajustes


class DashboardView(LoginRequiredMixin, TemplateView):
    """Dashboard global que agrega las tarjetas publicadas por cada módulo."""

    template_name = "core/dashboard.html"

    def get_context_data(self, **kwargs) -> dict:
        context = super().get_context_data(**kwargs)
        modules = get_finance_modules()

        tarjetas = []
        for config in modules:
            tarjetas.extend(config.get_dashboard_cards(self.request.user))

        modulos_disponibles = []
        for config in modules:
            item = config.get_nav_item()
            if item is not None and config.label != "core":
                modulos_disponibles.append(item)

        context.update(
            {
                "tarjetas": tarjetas,
                "modulos_disponibles": modulos_disponibles,
                "porcentaje_reserva": obtener_ajustes(self.request.user).porcentaje_reserva,
            }
        )
        return context


class AjustesView(LoginRequiredMixin, UpdateView):
    """Edición de preferencias transversales del usuario."""

    form_class = AjustesUsuarioForm
    template_name = "core/ajustes.html"
    success_url = reverse_lazy("core:ajustes")

    def get_object(self, queryset=None):
        return obtener_ajustes(self.request.user)

    def form_valid(self, form):
        messages.success(self.request, "Tus ajustes se han guardado correctamente.")
        return super().form_valid(form)
