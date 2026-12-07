"""Vistas del módulo de gastos."""

from __future__ import annotations

from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.paginator import Paginator
from django.db.models import Count
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views import View
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    TemplateView,
    UpdateView,
)

from apps.core.formatting import cuantizar

from .constants import MESES, TIPOS_GASTO, nombre_mes
from .forms import (
    CategoriaGastoForm,
    ConfirmarImporteForm,
    GastoFijoForm,
    GastoFijoMensualForm,
    GastoOpcionalForm,
)
from .models import CategoriaGasto, GastoFijo, GastoFijoMensual, GastoOpcional
from .presentation import (
    datos_grafico_categorias,
    datos_grafico_evolucion,
    datos_grafico_gasto_fijo,
    etiqueta_periodo,
    tarjetas_resumen,
)
from .services import (
    anios_disponibles,
    asegurar_gastos_fijos_del_mes,
    categorias_de_usuario,
    confirmar_registro_fijo,
    evolucion_gasto_fijo,
    evolucion_mensual,
    filtrar_gastos_opcionales,
    gastos_fijos_de_usuario,
    movimientos_del_periodo,
    registros_fijos_del_mes,
    reparto_por_categoria,
    resumen_financiero_mensual,
    resumen_mensual,
    total_de_gastos_opcionales,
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


def _categoria_valida(usuario, valor: str | None) -> int | None:
    """Devuelve el id de una categoría propia o ``None`` si no es válido."""
    categoria_id = _entero_opcional(valor)
    if categoria_id is None:
        return None
    if not CategoriaGasto.objects.filter(pk=categoria_id, usuario=usuario).exists():
        return None
    return categoria_id


# ---------------------------------------------------------------------------
# Mixins de aislamiento por usuario
# ---------------------------------------------------------------------------


class GastoFijoQuerysetMixin(LoginRequiredMixin):
    model = GastoFijo

    def get_queryset(self):
        return GastoFijo.objects.filter(usuario=self.request.user)


class GastoFijoMensualQuerysetMixin(LoginRequiredMixin):
    model = GastoFijoMensual

    def get_queryset(self):
        return GastoFijoMensual.objects.filter(
            gasto_fijo__usuario=self.request.user
        ).select_related("gasto_fijo", "gasto_fijo__categoria")


class GastoOpcionalQuerysetMixin(LoginRequiredMixin):
    model = GastoOpcional

    def get_queryset(self):
        return GastoOpcional.objects.filter(usuario=self.request.user).select_related("categoria")


class CategoriaQuerysetMixin(LoginRequiredMixin):
    model = CategoriaGasto

    def get_queryset(self):
        return CategoriaGasto.objects.filter(usuario=self.request.user)


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------


class DashboardView(LoginRequiredMixin, TemplateView):
    """Dashboard del módulo con tarjetas, gastos fijos del mes y gráficos."""

    template_name = "gastos/dashboard.html"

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

        asegurar_gastos_fijos_del_mes(usuario, anio, mes)
        gastos = resumen_mensual(usuario, anio, mes)
        financiero = resumen_financiero_mensual(usuario, anio, mes)
        registros = registros_fijos_del_mes(usuario, anio, mes).order_by(
            "gasto_fijo__categoria__orden",
            "gasto_fijo__nombre",
        )
        evolucion = evolucion_mensual(usuario, anio)
        reparto = reparto_por_categoria(usuario, anio, mes)
        opcionales = filtrar_gastos_opcionales(usuario, anio=anio, mes=mes)

        context.update(
            {
                "tarjetas": tarjetas_resumen(usuario, anio, mes),
                "resumen": gastos,
                "resumen_financiero": financiero,
                "registros_fijos": registros,
                "datos_grafico": datos_grafico_evolucion(evolucion),
                "datos_categorias": datos_grafico_categorias(reparto),
                "reparto": reparto,
                "opcionales_recientes": opcionales[:5],
                "anio_seleccionado": anio,
                "mes_seleccionado": mes,
                "anios": sorted(
                    {hoy.year, *anios_disponibles(usuario)},
                    reverse=True,
                ),
                "meses": MESES,
                "nombre_mes": nombre_mes(mes).lower(),
                "periodo": etiqueta_periodo(anio, mes),
            }
        )
        return context


class ConfirmarGastoFijoMensualView(LoginRequiredMixin, View):
    """Confirma en un clic el importe real de un gasto fijo del mes."""

    def post(self, request, pk: int):
        registro = get_object_or_404(
            GastoFijoMensual,
            pk=pk,
            gasto_fijo__usuario=request.user,
        )
        form = ConfirmarImporteForm(request.POST)
        if form.is_valid():
            registro = confirmar_registro_fijo(registro, form.cleaned_data["importe"])
            messages.success(
                request,
                f"«{registro.gasto_fijo.nombre}» confirmado para "
                f"{nombre_mes(registro.mes).lower()} de {registro.anio}.",
            )
        else:
            messages.error(
                request,
                "No se pudo confirmar el gasto: revisa el importe indicado.",
            )
        url = reverse("gastos:dashboard")
        return redirect(f"{url}?anio={registro.anio}&mes={registro.mes}")


# ---------------------------------------------------------------------------
# Gastos fijos: plantillas
# ---------------------------------------------------------------------------


class ListaGastosFijosView(LoginRequiredMixin, ListView):
    """Plantillas de gastos recurrentes, activas e inactivas."""

    model = GastoFijo
    template_name = "gastos/gasto_fijo_list.html"
    context_object_name = "gastos_fijos"
    paginate_by = 20

    def get_queryset(self):
        return (
            gastos_fijos_de_usuario(self.request.user)
            .annotate(numero_registros=Count("registros"))
            .order_by("nombre")
        )


class CrearGastoFijoView(LoginRequiredMixin, CreateView):
    model = GastoFijo
    form_class = GastoFijoForm
    template_name = "gastos/gasto_fijo_form.html"

    def get_form_kwargs(self) -> dict:
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def form_valid(self, form):
        form.instance.usuario = self.request.user
        response = super().form_valid(form)
        messages.success(self.request, "El gasto fijo se ha creado correctamente.")
        return response

    def get_success_url(self) -> str:
        return reverse("gastos:fijos")


class EditarGastoFijoView(GastoFijoQuerysetMixin, UpdateView):
    form_class = GastoFijoForm
    template_name = "gastos/gasto_fijo_form.html"

    def get_form_kwargs(self) -> dict:
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Los cambios se han guardado correctamente.")
        return response

    def get_success_url(self) -> str:
        return reverse("gastos:fijos")


class EliminarGastoFijoView(GastoFijoQuerysetMixin, DeleteView):
    template_name = "gastos/gasto_fijo_confirm_delete.html"
    success_url = reverse_lazy("gastos:fijos")

    def get_context_data(self, **kwargs) -> dict:
        context = super().get_context_data(**kwargs)
        context["numero_registros"] = self.object.registros.count()
        return context

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "El gasto fijo se ha eliminado.")
        return response


class AlternarGastoFijoView(LoginRequiredMixin, View):
    """Activa o desactiva una plantilla sin borrar su histórico."""

    def post(self, request, pk: int):
        gasto = get_object_or_404(GastoFijo, pk=pk, usuario=request.user)
        gasto.activo = not gasto.activo
        gasto.save(update_fields=["activo", "actualizado"])
        estado = "activado" if gasto.activo else "desactivado"
        messages.success(
            request,
            f"«{gasto.nombre}» se ha {estado}. Su histórico se conserva.",
        )
        return redirect("gastos:fijos")


class DetalleGastoFijoView(LoginRequiredMixin, DetailView):
    """Evolución mensual del importe de una plantilla y su media."""

    model = GastoFijo
    template_name = "gastos/gasto_fijo_detail.html"
    context_object_name = "gasto_fijo"

    def get_queryset(self):
        return GastoFijo.objects.filter(usuario=self.request.user).select_related("categoria")

    def get_context_data(self, **kwargs) -> dict:
        context = super().get_context_data(**kwargs)
        evolucion = evolucion_gasto_fijo(self.object)
        context.update(
            {
                "evolucion": evolucion,
                "datos_grafico": datos_grafico_gasto_fijo(evolucion),
                "registros": self.object.registros.order_by("-anio", "-mes"),
            }
        )
        return context


class EditarGastoFijoMensualView(GastoFijoMensualQuerysetMixin, UpdateView):
    """Edita el importe real y el estado de un mes concreto."""

    form_class = GastoFijoMensualForm
    template_name = "gastos/gasto_fijo_mensual_form.html"

    def get_context_data(self, **kwargs) -> dict:
        context = super().get_context_data(**kwargs)
        context["gasto_fijo"] = self.object.gasto_fijo
        return context

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "El importe del mes se ha guardado.")
        return response

    def get_success_url(self) -> str:
        url = reverse("gastos:dashboard")
        return f"{url}?anio={self.object.anio}&mes={self.object.mes}"


# ---------------------------------------------------------------------------
# Gastos opcionales
# ---------------------------------------------------------------------------


class ListaGastosOpcionalesView(LoginRequiredMixin, ListView):
    """Gastos puntuales con filtros por año, mes y categoría."""

    model = GastoOpcional
    template_name = "gastos/gasto_opcional_list.html"
    context_object_name = "gastos"
    paginate_by = 15

    def _leer_filtros(self) -> dict:
        return {
            "anio": _entero_opcional(self.request.GET.get("anio")),
            "mes": _entero_opcional(self.request.GET.get("mes")),
            "categoria_id": _categoria_valida(
                self.request.user,
                self.request.GET.get("categoria"),
            ),
        }

    def get_queryset(self):
        self.filtros = self._leer_filtros()
        return filtrar_gastos_opcionales(self.request.user, **self.filtros)

    def get_context_data(self, **kwargs) -> dict:
        context = super().get_context_data(**kwargs)
        if not hasattr(self, "filtros"):
            self.filtros = self._leer_filtros()
        hoy = timezone.localdate()
        queryset = filtrar_gastos_opcionales(self.request.user, **self.filtros)
        numero = queryset.count()
        total = total_de_gastos_opcionales(queryset)
        context.update(
            {
                "filtros": self.filtros,
                "hay_filtros": any(valor for valor in self.filtros.values()),
                "total_filtrado": total,
                "numero_filtrado": numero,
                "media_filtrada": (cuantizar(total / numero) if numero else Decimal("0.00")),
                "anios": sorted(
                    {hoy.year, *anios_disponibles(self.request.user)},
                    reverse=True,
                ),
                "meses": MESES,
                "categorias": categorias_de_usuario(self.request.user),
            }
        )
        return context


class CrearGastoOpcionalView(LoginRequiredMixin, CreateView):
    model = GastoOpcional
    form_class = GastoOpcionalForm
    template_name = "gastos/gasto_opcional_form.html"

    def get_initial(self) -> dict:
        return {"fecha": timezone.localdate()}

    def get_form_kwargs(self) -> dict:
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def form_valid(self, form):
        form.instance.usuario = self.request.user
        response = super().form_valid(form)
        messages.success(self.request, "El gasto se ha registrado correctamente.")
        return response

    def get_success_url(self) -> str:
        return reverse("gastos:opcionales")


class EditarGastoOpcionalView(GastoOpcionalQuerysetMixin, UpdateView):
    form_class = GastoOpcionalForm
    template_name = "gastos/gasto_opcional_form.html"

    def get_form_kwargs(self) -> dict:
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Los cambios se han guardado correctamente.")
        return response

    def get_success_url(self) -> str:
        return reverse("gastos:opcionales")


class EliminarGastoOpcionalView(GastoOpcionalQuerysetMixin, DeleteView):
    template_name = "gastos/gasto_opcional_confirm_delete.html"
    success_url = reverse_lazy("gastos:opcionales")

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "El gasto se ha eliminado.")
        return response


# ---------------------------------------------------------------------------
# Listado unificado
# ---------------------------------------------------------------------------


class MovimientosView(LoginRequiredMixin, TemplateView):
    """Listado conjunto de gastos fijos y opcionales con filtros."""

    template_name = "gastos/movimientos.html"

    def get_context_data(self, **kwargs) -> dict:
        context = super().get_context_data(**kwargs)
        usuario = self.request.user
        hoy = timezone.localdate()

        tipo = self.request.GET.get("tipo")
        if tipo not in TIPOS_GASTO:
            tipo = None

        filtros = {
            "anio": _entero_opcional(self.request.GET.get("anio")),
            "mes": _entero_opcional(self.request.GET.get("mes")),
            "tipo": tipo,
            "categoria_id": _categoria_valida(
                usuario,
                self.request.GET.get("categoria"),
            ),
        }

        movimientos = movimientos_del_periodo(usuario, **filtros)
        paginator = Paginator(movimientos, 20)
        page_obj = paginator.get_page(self.request.GET.get("page"))
        total = cuantizar(sum((movimiento.importe for movimiento in movimientos), Decimal("0.00")))

        context.update(
            {
                "filtros": filtros,
                "hay_filtros": any(valor for valor in filtros.values()),
                "movimientos": page_obj.object_list,
                "page_obj": page_obj,
                "paginator": paginator,
                "is_paginated": page_obj.has_other_pages(),
                "numero_movimientos": len(movimientos),
                "total_filtrado": total,
                "anios": sorted(
                    {hoy.year, *anios_disponibles(usuario)},
                    reverse=True,
                ),
                "meses": MESES,
                "tipos": TIPOS_GASTO,
                "categorias": categorias_de_usuario(usuario),
            }
        )
        return context


# ---------------------------------------------------------------------------
# Categorías
# ---------------------------------------------------------------------------


class ListaCategoriasView(LoginRequiredMixin, ListView):
    """Categorías del usuario con formulario de alta rápida."""

    model = CategoriaGasto
    template_name = "gastos/categoria_list.html"
    context_object_name = "categorias"

    def get_queryset(self):
        return (
            categorias_de_usuario(self.request.user)
            .annotate(
                num_fijos=Count("gastos_fijos", distinct=True),
                num_opcionales=Count("gastos_opcionales", distinct=True),
            )
            .order_by("orden", "nombre")
        )

    def get_context_data(self, **kwargs) -> dict:
        context = super().get_context_data(**kwargs)
        context["form"] = CategoriaGastoForm(user=self.request.user)
        return context


class CrearCategoriaView(LoginRequiredMixin, CreateView):
    model = CategoriaGasto
    form_class = CategoriaGastoForm
    template_name = "gastos/categoria_form.html"

    def get_form_kwargs(self) -> dict:
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def form_valid(self, form):
        form.instance.usuario = self.request.user
        response = super().form_valid(form)
        messages.success(self.request, "La categoría se ha creado.")
        return response

    def get_success_url(self) -> str:
        return reverse("gastos:categorias")


class EditarCategoriaView(CategoriaQuerysetMixin, UpdateView):
    form_class = CategoriaGastoForm
    template_name = "gastos/categoria_form.html"

    def get_form_kwargs(self) -> dict:
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "La categoría se ha actualizado.")
        return response

    def get_success_url(self) -> str:
        return reverse("gastos:categorias")


class EliminarCategoriaView(CategoriaQuerysetMixin, DeleteView):
    template_name = "gastos/categoria_confirm_delete.html"
    success_url = reverse_lazy("gastos:categorias")

    def get_context_data(self, **kwargs) -> dict:
        context = super().get_context_data(**kwargs)
        context["num_fijos"] = self.object.gastos_fijos.count()
        context["num_opcionales"] = self.object.gastos_opcionales.count()
        return context

    def form_valid(self, form):
        try:
            response = super().form_valid(form)
        except ProtectedError:
            messages.error(
                self.request,
                "No puedes borrar una categoría que tiene gastos asociados. "
                "Cambia esos gastos a otra categoría primero.",
            )
            return redirect("gastos:categorias")
        messages.success(self.request, "La categoría se ha eliminado.")
        return response
