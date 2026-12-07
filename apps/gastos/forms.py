"""Formularios del módulo de gastos."""

from __future__ import annotations

from decimal import Decimal

from django import forms
from django.core.exceptions import ValidationError

from apps.core.forms import StyledFormMixin

from .models import CategoriaGasto, GastoFijo, GastoFijoMensual, GastoOpcional
from .services import categorias_de_usuario


class CategoriaFiltradaMixin:
    """Limita las categorías disponibles a las del usuario autenticado."""

    def __init__(self, *args, user=None, **kwargs) -> None:
        self.user = user
        super().__init__(*args, **kwargs)
        if user is not None and "categoria" in self.fields:
            self.fields["categoria"].queryset = categorias_de_usuario(user)


class CategoriaGastoForm(StyledFormMixin, forms.ModelForm):
    """Alta y edición de una categoría propia."""

    class Meta:
        model = CategoriaGasto
        fields = ["nombre", "color"]
        labels = {"nombre": "Nombre", "color": "Color"}
        widgets = {
            "nombre": forms.TextInput(attrs={"placeholder": "Ej. Mascotas", "autocomplete": "off"}),
        }

    def __init__(self, *args, user=None, **kwargs) -> None:
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_nombre(self) -> str:
        nombre = self.cleaned_data["nombre"].strip()
        if not nombre:
            raise ValidationError("Escribe un nombre para la categoría.")
        existentes = CategoriaGasto.objects.filter(
            usuario=self.user,
            nombre__iexact=nombre,
        )
        if self.instance.pk:
            existentes = existentes.exclude(pk=self.instance.pk)
        if existentes.exists():
            raise ValidationError("Ya tienes una categoría con este nombre.")
        return nombre


class GastoFijoForm(CategoriaFiltradaMixin, StyledFormMixin, forms.ModelForm):
    """Plantilla de un gasto recurrente."""

    class Meta:
        model = GastoFijo
        fields = ["nombre", "categoria", "importe_estimado", "activo", "notas"]
        labels = {
            "nombre": "Nombre",
            "categoria": "Categoría",
            "importe_estimado": "Importe estimado",
            "activo": "Activo",
            "notas": "Notas",
        }
        widgets = {
            "nombre": forms.TextInput(attrs={"placeholder": "Ej. Teléfono", "autocomplete": "off"}),
            "importe_estimado": forms.TextInput(
                attrs={
                    "inputmode": "decimal",
                    "placeholder": "0,00 (opcional)",
                    "autocomplete": "off",
                    "data-importe": "true",
                }
            ),
            "notas": forms.Textarea(
                attrs={
                    "rows": 3,
                    "placeholder": "Detalles opcionales (compañía, número de contrato...)",
                }
            ),
        }

    def __init__(self, *args, user=None, **kwargs) -> None:
        super().__init__(*args, user=user, **kwargs)
        # Acepta "1.234,56" además de "1234.56".
        self.fields["importe_estimado"].localize = True

    def clean_nombre(self) -> str:
        nombre = self.cleaned_data["nombre"].strip()
        if not nombre:
            raise ValidationError("Escribe un nombre para el gasto fijo.")
        existentes = GastoFijo.objects.filter(
            usuario=self.user,
            nombre__iexact=nombre,
        )
        if self.instance.pk:
            existentes = existentes.exclude(pk=self.instance.pk)
        if existentes.exists():
            raise ValidationError("Ya tienes un gasto fijo con este nombre.")
        return nombre

    def clean_importe_estimado(self):
        importe = self.cleaned_data.get("importe_estimado")
        if importe is not None and importe < 0:
            raise ValidationError("El importe estimado no puede ser negativo.")
        return importe


class GastoFijoMensualForm(StyledFormMixin, forms.ModelForm):
    """Importe real y estado de un gasto fijo en un mes concreto."""

    class Meta:
        model = GastoFijoMensual
        fields = ["importe", "confirmado", "notas"]
        labels = {
            "importe": "Importe real",
            "confirmado": "Confirmado",
            "notas": "Notas del mes",
        }
        widgets = {
            "importe": forms.TextInput(
                attrs={
                    "inputmode": "decimal",
                    "placeholder": "0,00",
                    "autocomplete": "off",
                    "data-importe": "true",
                }
            ),
            "notas": forms.Textarea(attrs={"rows": 2, "placeholder": "Opcional"}),
        }

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.fields["importe"].localize = True


class ConfirmarImporteForm(forms.Form):
    """Solo el importe, para confirmar un registro desde el dashboard."""

    importe = forms.DecimalField(
        label="Importe real",
        max_digits=12,
        decimal_places=2,
        min_value=Decimal("0.00"),
        localize=True,
        widget=forms.TextInput(
            attrs={
                "inputmode": "decimal",
                "placeholder": "0,00",
                "autocomplete": "off",
            }
        ),
    )


class GastoOpcionalForm(CategoriaFiltradaMixin, StyledFormMixin, forms.ModelForm):
    """Alta y edición de un gasto puntual."""

    class Meta:
        model = GastoOpcional
        fields = ["fecha", "concepto", "importe", "categoria", "notas"]
        labels = {
            "fecha": "Fecha",
            "concepto": "Concepto",
            "importe": "Importe",
            "categoria": "Categoría",
            "notas": "Notas",
        }
        widgets = {
            "fecha": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "concepto": forms.TextInput(
                attrs={"placeholder": "Ej. Cena con amigos", "autocomplete": "off"}
            ),
            "importe": forms.TextInput(
                attrs={
                    "inputmode": "decimal",
                    "placeholder": "0,00",
                    "autocomplete": "off",
                    "data-importe": "true",
                }
            ),
            "notas": forms.Textarea(attrs={"rows": 3, "placeholder": "Detalles opcionales"}),
        }

    def __init__(self, *args, user=None, **kwargs) -> None:
        super().__init__(*args, user=user, **kwargs)
        self.fields["importe"].localize = True
