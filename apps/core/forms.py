"""Formularios base y ajustes compartidos."""

from __future__ import annotations

from django import forms

from .models import AjustesUsuario

INPUT_CLASSES = (
    "block w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm "
    "text-slate-900 shadow-sm outline-none transition placeholder:text-slate-400 "
    "focus:border-emerald-500 focus:ring-4 focus:ring-emerald-500/10 "
    "dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100 "
    "dark:placeholder:text-slate-500 dark:focus:border-emerald-400 "
    "dark:focus:ring-emerald-400/10"
)
SELECT_CLASSES = f"{INPUT_CLASSES} cursor-pointer pr-10"
TEXTAREA_CLASSES = f"{INPUT_CLASSES} min-h-28 resize-y"
CHECKBOX_CLASSES = (
    "size-4 rounded border-slate-300 text-emerald-600 focus:ring-emerald-500/30 "
    "dark:border-slate-600 dark:bg-slate-800"
)


class StyledFormMixin:
    """Aplica los estilos del sistema de diseño a todos los widgets del formulario."""

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                classes = CHECKBOX_CLASSES
            elif isinstance(widget, forms.Select):
                classes = SELECT_CLASSES
            elif isinstance(widget, forms.Textarea):
                classes = TEXTAREA_CLASSES
            else:
                classes = INPUT_CLASSES

            existing = widget.attrs.get("class", "")
            widget.attrs["class"] = f"{existing} {classes}".strip()


class AjustesUsuarioForm(StyledFormMixin, forms.ModelForm):
    """Permite personalizar el porcentaje de reserva."""

    class Meta:
        model = AjustesUsuario
        fields = ["porcentaje_reserva"]
        labels = {"porcentaje_reserva": "Porcentaje de reserva"}
        widgets = {
            "porcentaje_reserva": forms.TextInput(
                attrs={
                    "inputmode": "decimal",
                    "placeholder": "10,00",
                    "autocomplete": "off",
                }
            )
        }

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        # Permite escribir tanto "10" como "7,5" o "7.5".
        self.fields["porcentaje_reserva"].localize = True
