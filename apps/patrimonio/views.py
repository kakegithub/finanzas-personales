"""Vistas del módulo de patrimonio."""

from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import transaction
from django.db.models import Count, Q, QuerySet
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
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

from .forms import ActivoForm, ConfirmarImporteForm, TipoActivoForm
from .models import Activo, TipoActivo
from .presentation import (
    datos_grafico_activo,
    datos_grafico_evolucion_patrimonio,
    datos_grafico_patrimonio_cuenta,
    datos_grafico_patrimonio_tipo,
    tarjetas_patrimonio,
)
from .services import (
    activos_activos,
    activos_de_usuario,
    actualizar_todos_los_valores,
    actualizar_valor_activo,
    cambiar_estado_activo,
    historial_valores,
    tipos_de_usuario,
)


def _activos_filtrados(request: HttpRequest) -> tuple[QuerySet[Activo], dict]:
    """Aplica los filtros compartidos por el dashboard y el listado completo."""
    usuario = request.user
    queryset = activos_de_usuario(usuario)
    tipos = tipos_de_usuario(usuario)

    tipo_id = request.GET.get("tipo", "")
    try:
        tipo_pk = int(tipo_id)
    except (TypeError, ValueError):
        tipo_pk = None
    if (
        tipo_pk is not None
        and 0 < tipo_pk <= 9223372036854775807
        and tipos.filter(pk=tipo_pk).exists()
    ):
        queryset = queryset.filter(tipo_id=tipo_pk)
    else:
        tipo_id = ""

    bloque = request.GET.get("bloque", "")
    if bloque not in TipoActivo.Bloque.values:
        bloque = ""
    if bloque:
        queryset = queryset.filter(bloque=bloque)

    estado = request.GET.get("activo", "true")
    if estado not in {"", "true", "false"}:
        estado = "true"
    if estado:
        queryset = queryset.filter(activo=estado == "true")

    busqueda = request.GET.get("q", "").strip()
    if busqueda:
        queryset = queryset.filter(
            Q(nombre__icontains=busqueda) | Q(entidad_plataforma__icontains=busqueda)
        )

    filtros = {"tipo": tipo_id, "bloque": bloque, "activo": estado, "q": busqueda}
    return queryset.order_by("bloque", "nombre"), filtros


def _contexto_filtros(filtros: dict) -> dict:
    return {
        "filtros": filtros,
        "filtro_tipo": filtros["tipo"],
        "filtro_activo": filtros["activo"],
        "hay_filtros": bool(
            filtros["tipo"] or filtros["bloque"] or filtros["q"] or filtros["activo"] != "true"
        ),
    }


# ---------------------------------------------------------------------------
# Panel y listado
# ---------------------------------------------------------------------------


class DashboardPatrimonioView(LoginRequiredMixin, TemplateView):
    template_name = "patrimonio/dashboard.html"

    def get_context_data(self, **kwargs) -> dict:
        context = super().get_context_data(**kwargs)
        activos, filtros = _activos_filtrados(self.request)
        evolucion_bloque = self.request.GET.get("evolucion", "")
        if evolucion_bloque not in {"", *TipoActivo.Bloque.values}:
            evolucion_bloque = ""

        context.update(
            {
                "tarjetas": tarjetas_patrimonio(self.request.user),
                "activos": activos,
                "tipos": tipos_de_usuario(self.request.user),
                "bloques": TipoActivo.Bloque.choices,
                "datos_grafico_tipo": datos_grafico_patrimonio_tipo(self.request.user),
                "datos_grafico_cuenta": datos_grafico_patrimonio_cuenta(self.request.user),
                "evolucion": datos_grafico_evolucion_patrimonio(
                    self.request.user, evolucion_bloque
                ),
                "evolucion_seleccionada": evolucion_bloque,
                **_contexto_filtros(filtros),
            }
        )
        return context


class ListaActivosView(LoginRequiredMixin, ListView):
    template_name = "patrimonio/activo_list.html"
    context_object_name = "activos"
    paginate_by = 20

    def get_queryset(self) -> QuerySet[Activo]:
        queryset, self.filtros = _activos_filtrados(self.request)
        return queryset

    def get_context_data(self, **kwargs) -> dict:
        context = super().get_context_data(**kwargs)
        context.update(
            {
                "tipos": tipos_de_usuario(self.request.user),
                "bloques": TipoActivo.Bloque.choices,
                "total_activos": activos_activos(self.request.user).count(),
                **_contexto_filtros(self.filtros),
            }
        )
        return context


# ---------------------------------------------------------------------------
# Alta, edición, archivo, detalle y borrado de activos
# ---------------------------------------------------------------------------


class ActivoQuerysetMixin(LoginRequiredMixin):
    def get_queryset(self) -> QuerySet[Activo]:
        return activos_de_usuario(self.request.user)


class ActivoFormMixin(ActivoQuerysetMixin):
    form_class = ActivoForm
    template_name = "patrimonio/activo_form.html"
    success_url = reverse_lazy("patrimonio:activos")

    def get_form_kwargs(self) -> dict:
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    @transaction.atomic
    def form_valid(self, form: ActivoForm) -> HttpResponse:
        valor_anterior = form.valor_anterior
        es_nuevo = self.object is None
        response = super().form_valid(form)
        valor_nuevo = cuantizar(self.object.importe_actual)
        if es_nuevo or valor_anterior != valor_nuevo:
            actualizar_valor_activo(self.object, valor_nuevo, usuario=self.request.user)
        messages.success(
            self.request,
            "Cuenta/activo creado correctamente."
            if es_nuevo
            else "Cuenta/activo actualizado correctamente.",
        )
        return response


class CrearActivoView(ActivoFormMixin, CreateView):
    pass


class EditarActivoView(ActivoFormMixin, UpdateView):
    pass


class AlternarActivoView(ActivoQuerysetMixin, View):
    """Archiva o reactiva un activo mediante POST, conservando su historial."""

    def post(self, request: HttpRequest, pk: int) -> HttpResponse:
        activo = get_object_or_404(self.get_queryset(), pk=pk)
        cambiar_estado_activo(activo, activo=not activo.activo)
        messages.success(
            request,
            f"«{activo.nombre}» se ha {'reactivado' if activo.activo else 'archivado'}.",
        )
        return redirect("patrimonio:activos")


class DetalleActivoView(ActivoQuerysetMixin, DetailView):
    template_name = "patrimonio/activo_detail.html"
    context_object_name = "activo"

    def get_context_data(self, **kwargs) -> dict:
        context = super().get_context_data(**kwargs)
        context["historial"] = historial_valores(self.object)
        context["datos_grafico"] = datos_grafico_activo(self.object)
        return context


class EliminarActivoView(ActivoQuerysetMixin, DeleteView):
    template_name = "patrimonio/activo_confirm_delete.html"
    success_url = reverse_lazy("patrimonio:activos")

    def form_valid(self, form) -> HttpResponse:
        nombre = self.object.nombre
        response = super().form_valid(form)
        messages.success(self.request, f"«{nombre}» y su historial se han eliminado.")
        return response


# ---------------------------------------------------------------------------
# Actualización rápida de saldos
# ---------------------------------------------------------------------------


class QuickUpdateValoresView(LoginRequiredMixin, TemplateView):
    template_name = "patrimonio/quick_update.html"

    def _filas(self) -> list[dict]:
        filas = []
        for activo in activos_activos(self.request.user).order_by("bloque", "nombre"):
            nombre_campo = f"valor_{activo.pk}"
            valor = self.request.POST.get(nombre_campo, activo.importe_actual)
            form = ConfirmarImporteForm(
                data={"importe": self.request.POST.get(nombre_campo, "")}
                if self.request.method == "POST"
                else None,
                initial={"importe": activo.importe_actual},
            )
            form.fields["importe"].label = f"Nuevo valor de {activo.nombre} (EUR)"
            filas.append({"activo": activo, "form": form, "valor": valor})
        return filas

    def get_context_data(self, **kwargs) -> dict:
        context = super().get_context_data(**kwargs)
        context["filas"] = kwargs.get("filas", self._filas())
        return context

    def post(self, request: HttpRequest, *args, **kwargs) -> HttpResponse:
        filas = self._filas()
        validaciones = [fila["form"].is_valid() for fila in filas]
        if not all(validaciones):
            messages.error(request, "Revisa los importes marcados antes de continuar.")
            return self.render_to_response(self.get_context_data(filas=filas))

        valores = {fila["activo"].pk: fila["form"].cleaned_data["importe"] for fila in filas}
        creados = actualizar_todos_los_valores(request.user, valores)
        if creados:
            messages.success(
                request,
                f"Se han actualizado {len(creados)} saldo{'s' if len(creados) != 1 else ''}.",
            )
        else:
            messages.info(request, "Los saldos no han cambiado; no se ha creado historial nuevo.")
        return redirect("patrimonio:dashboard")


# ---------------------------------------------------------------------------
# Gestión de tipos de activo
# ---------------------------------------------------------------------------


class TipoActivoQuerysetMixin(LoginRequiredMixin):
    def get_queryset(self) -> QuerySet[TipoActivo]:
        return tipos_de_usuario(self.request.user)


class ListaTiposActivoView(TipoActivoQuerysetMixin, ListView):
    template_name = "patrimonio/tipo_list.html"
    context_object_name = "tipos"

    def get_queryset(self) -> QuerySet[TipoActivo]:
        return super().get_queryset().annotate(numero_activos=Count("activos"))


class TipoActivoFormMixin(TipoActivoQuerysetMixin):
    form_class = TipoActivoForm
    template_name = "patrimonio/tipo_form.html"
    success_url = reverse_lazy("patrimonio:tipos")

    def get_form_kwargs(self) -> dict:
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def form_valid(self, form: TipoActivoForm) -> HttpResponse:
        messages.success(self.request, "El tipo de activo se ha guardado correctamente.")
        return super().form_valid(form)


class CrearTipoActivoView(TipoActivoFormMixin, CreateView):
    pass


class EditarTipoActivoView(TipoActivoFormMixin, UpdateView):
    pass


class EliminarTipoActivoView(TipoActivoQuerysetMixin, DeleteView):
    template_name = "patrimonio/tipo_confirm_delete.html"
    success_url = reverse_lazy("patrimonio:tipos")

    def get_context_data(self, **kwargs) -> dict:
        context = super().get_context_data(**kwargs)
        context["tiene_activos"] = self.object.activos.exists()
        return context

    def form_valid(self, form) -> HttpResponse:
        if self.object.activos.exists():
            messages.error(
                self.request,
                "No puedes borrar un tipo que tiene cuentas o inversiones asociadas.",
            )
            return self.render_to_response(self.get_context_data())
        response = super().form_valid(form)
        messages.success(self.request, "El tipo de activo se ha eliminado.")
        return response
