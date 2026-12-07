"""Vistas del módulo de ingresos."""

from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views.generic import CreateView, DeleteView, ListView, TemplateView, UpdateView

from .constants import MESES, nombre_mes
from .forms import IngresoForm
from .models import Ingreso
from .presentation import datos_grafico, etiqueta_periodo, tarjetas_resumen
from .services import (
    anios_disponibles,
    desglose_de_queryset,
    evolucion_mensual,
    filtrar_ingresos,
    ingresos_del_mes,
    obtener_porcentaje_reserva,
)


def _entero_parametro(
    valor: str | None,
    *,
    predeterminado: int,
    minimo: int | None = None,
    maximo: int | None = None,
) -> int:
    """Convierte un parámetro GET en entero, con límites y valor de respaldo."""
    try:
        numero = int(valor)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return predeterminado
    if minimo is not None and numero < minimo:
        return predeterminado
    if maximo is not None and numero > maximo:
        return predeterminado
    return numero


def _entero_opcional(valor: str | None) -> int | None:
    if valor in (None, ""):
        return None
    try:
        return int(valor)
    except (TypeError, ValueError):
        return None


class IngresoQuerysetMixin(LoginRequiredMixin):
    """Garantiza que cada usuario solo pueda operar sobre sus propios ingresos."""

    model = Ingreso

    def get_queryset(self):
        return Ingreso.objects.filter(usuario=self.request.user)


class DashboardView(LoginRequiredMixin, TemplateView):
    """Dashboard del módulo con tarjetas, gráfico y últimos movimientos."""

    template_name = "ingresos/dashboard.html"

    def get_context_data(self, **kwargs) -> dict:
        context = super().get_context_data(**kwargs)
        usuario = self.request.user
        hoy = timezone.localdate()

        anio = _entero_parametro(
            self.request.GET.get("anio"),
            predeterminado=hoy.year,
            minimo=1900,
            maximo=2200,
        )
        mes = _entero_parametro(
            self.request.GET.get("mes"),
            predeterminado=hoy.month,
            minimo=1,
            maximo=12,
        )

        porcentaje = obtener_porcentaje_reserva(usuario)
        evolucion = evolucion_mensual(usuario, anio, porcentaje)
        anios = sorted({hoy.year, *anios_disponibles(usuario)}, reverse=True)
        ultimos = ingresos_del_mes(usuario, anio, mes).order_by("-fecha", "-creado")[:5]

        context.update(
            {
                "tarjetas": tarjetas_resumen(usuario, anio, mes),
                "datos_grafico": datos_grafico(evolucion),
                "evolucion": evolucion,
                "ultimos_ingresos": ultimos,
                "porcentaje_reserva": porcentaje,
                "anio_seleccionado": anio,
                "mes_seleccionado": mes,
                "anios": anios,
                "meses": MESES,
                "nombre_mes": nombre_mes(mes).lower(),
                "periodo": etiqueta_periodo(anio, mes),
            }
        )
        return context


class ListaIngresosView(LoginRequiredMixin, ListView):
    """Listado paginado con filtros por año, mes y categoría."""

    model = Ingreso
    template_name = "ingresos/ingreso_list.html"
    context_object_name = "ingresos"
    paginate_by = 15

    def _leer_filtros(self) -> dict:
        categoria = self.request.GET.get("categoria") or None
        if categoria not in Ingreso.Categoria.values:
            categoria = None
        return {
            "anio": _entero_opcional(self.request.GET.get("anio")),
            "mes": _entero_opcional(self.request.GET.get("mes")),
            "categoria": categoria,
        }

    def get_queryset(self):
        self.filtros = self._leer_filtros()
        return filtrar_ingresos(self.request.user, **self.filtros)

    def get_context_data(self, **kwargs) -> dict:
        context = super().get_context_data(**kwargs)
        if not hasattr(self, "filtros"):
            self.filtros = self._leer_filtros()

        porcentaje = obtener_porcentaje_reserva(self.request.user)
        queryset = filtrar_ingresos(self.request.user, **self.filtros)
        hoy = timezone.localdate()

        context.update(
            {
                "filtros": self.filtros,
                "hay_filtros": any(valor for valor in self.filtros.values()),
                "desglose": desglose_de_queryset(queryset, porcentaje),
                "porcentaje_reserva": porcentaje,
                "anios": sorted({hoy.year, *anios_disponibles(self.request.user)}, reverse=True),
                "meses": MESES,
                "categorias": Ingreso.Categoria.choices,
            }
        )
        return context


class CrearIngresoView(LoginRequiredMixin, CreateView):
    """Alta de un ingreso asignado automáticamente al usuario autenticado."""

    model = Ingreso
    form_class = IngresoForm
    template_name = "ingresos/ingreso_form.html"

    def get_initial(self) -> dict:
        return {"fecha": timezone.localdate()}

    def get_context_data(self, **kwargs) -> dict:
        context = super().get_context_data(**kwargs)
        context.update(
            {
                "es_edicion": False,
                "porcentaje_reserva": obtener_porcentaje_reserva(self.request.user),
            }
        )
        return context

    def form_valid(self, form):
        form.instance.usuario = self.request.user
        response = super().form_valid(form)
        messages.success(self.request, "El ingreso se ha registrado correctamente.")
        return response

    def get_success_url(self) -> str:
        return reverse("ingresos:lista")


class EditarIngresoView(IngresoQuerysetMixin, UpdateView):
    """Edición limitada a los ingresos del propio usuario."""

    form_class = IngresoForm
    template_name = "ingresos/ingreso_form.html"

    def get_context_data(self, **kwargs) -> dict:
        context = super().get_context_data(**kwargs)
        context.update(
            {
                "es_edicion": True,
                "porcentaje_reserva": obtener_porcentaje_reserva(self.request.user),
            }
        )
        return context

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Los cambios se han guardado correctamente.")
        return response

    def get_success_url(self) -> str:
        return reverse("ingresos:lista")


class EliminarIngresoView(IngresoQuerysetMixin, DeleteView):
    """Confirmación y borrado de un ingreso propio."""

    template_name = "ingresos/ingreso_confirm_delete.html"
    success_url = reverse_lazy("ingresos:lista")

    def get_context_data(self, **kwargs) -> dict:
        context = super().get_context_data(**kwargs)
        context["porcentaje_reserva"] = obtener_porcentaje_reserva(self.request.user)
        return context

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "El ingreso se ha eliminado.")
        return response
