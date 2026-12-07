"""Formulario de alta y edición de ingresos."""

from __future__ import annotations

from django import forms

from apps.core.forms import StyledFormMixin

from .models import Ingreso


class IngresoForm(StyledFormMixin, forms.ModelForm):
    """Formulario de ingreso con importes localizados en formato español."""

    class Meta:
        model = Ingreso
        fields = ["fecha", "concepto", "importe", "categoria", "notas"]
        labels = {
            "fecha": "Fecha",
            "concepto": "Concepto",
            "importe": "Importe bruto",
            "categoria": "Categoría",
            "notas": "Notas",
        }
        widgets = {
            "fecha": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "concepto": forms.TextInput(
                attrs={"placeholder": "Ej. Nómina de diciembre", "autocomplete": "off"}
            ),
            "importe": forms.TextInput(
                attrs={
                    "inputmode": "decimal",
                    "placeholder": "0,00",
                    "autocomplete": "off",
                    "data-importe": "true",
                }
            ),
            "notas": forms.Textarea(
                attrs={
                    "rows": 3,
                    "placeholder": "Detalles opcionales (cliente, proyecto, etc.)",
                }
            ),
        }

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        # Acepta "1.234,56" además de "1234.56".
        self.fields["importe"].localize = True
