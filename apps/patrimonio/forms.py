"""Formularios del módulo de patrimonio."""

from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING

from django import forms
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.core.forms import StyledFormMixin

from .models import Activo, TipoActivo
from .services import tipos_de_usuario

if TYPE_CHECKING:
    from django.contrib.auth.models import AbstractBaseUser

CERO = Decimal("0.00")


class TipoActivoForm(StyledFormMixin, forms.ModelForm):
    """Alta y edición de un tipo de activo propio."""

    class Meta:
        model = TipoActivo
        fields = ["nombre", "bloque", "color"]
        widgets = {
            "nombre": forms.TextInput(
                attrs={"placeholder": "Ej. Criptomoneda", "autocomplete": "off"}
            ),
        }

    def __init__(self, *args, user: AbstractBaseUser, **kwargs) -> None:
        self.user = user
        super().__init__(*args, **kwargs)
        self.bloque_anterior = self.instance.bloque if self.instance.pk else None

    def clean_nombre(self) -> str:
        nombre = self.cleaned_data["nombre"].strip()
        existentes = TipoActivo.objects.filter(usuario=self.user, nombre__iexact=nombre)
        if self.instance.pk:
            existentes = existentes.exclude(pk=self.instance.pk)
        if existentes.exists():
            raise ValidationError("Ya tienes un tipo de activo con este nombre.")
        return nombre

    def clean(self) -> dict:
        cleaned_data = super().clean()
        if (
            self.instance.pk
            and cleaned_data.get("bloque") == TipoActivo.Bloque.EFECTIVO
            and self.instance.activos.filter(importe_invertido__isnull=False).exists()
        ):
            self.add_error(
                "bloque",
                "Hay activos con importe invertido. Retíralo antes de moverlos a efectivo.",
            )
        return cleaned_data

    @transaction.atomic
    def save(self, commit: bool = True) -> TipoActivo:
        tipo = super().save(commit=False)
        tipo.usuario = self.user
        if commit:
            tipo.save()
            if self.bloque_anterior != tipo.bloque:
                tipo.activos.update(bloque=tipo.bloque)
            self.save_m2m()
        return tipo


class ActivoForm(StyledFormMixin, forms.ModelForm):
    """Alta y edición de una cuenta o inversión."""

    importe_actual = forms.DecimalField(
        label="Valor actual (EUR)",
        max_digits=12,
        decimal_places=2,
        min_value=CERO,
        localize=True,
        widget=forms.TextInput(
            attrs={"inputmode": "decimal", "placeholder": "0,00", "autocomplete": "off"}
        ),
    )
    importe_invertido = forms.DecimalField(
        label="Importe invertido (EUR)",
        max_digits=12,
        decimal_places=2,
        min_value=CERO,
        required=False,
        localize=True,
        help_text="Opcional. Permite calcular la ganancia o pérdida de una inversión.",
        widget=forms.TextInput(
            attrs={
                "inputmode": "decimal",
                "placeholder": "0,00 (opcional)",
                "autocomplete": "off",
            }
        ),
    )
    cantidad = forms.DecimalField(
        label="Cantidad",
        max_digits=15,
        decimal_places=8,
        min_value=CERO,
        required=False,
        localize=True,
        help_text="Opcional. Admite hasta 8 decimales para criptomonedas o participaciones.",
        widget=forms.TextInput(
            attrs={
                "inputmode": "decimal",
                "placeholder": "0,00000000 (opcional)",
                "autocomplete": "off",
            }
        ),
    )

    class Meta:
        model = Activo
        fields = [
            "nombre",
            "tipo",
            "entidad_plataforma",
            "importe_actual",
            "importe_invertido",
            "cantidad",
            "notas",
            "activo",
        ]
        widgets = {
            "nombre": forms.TextInput(
                attrs={
                    "placeholder": "Ej. Cajamar, Trade Republic, Bitcoin",
                    "autocomplete": "off",
                }
            ),
            "entidad_plataforma": forms.TextInput(
                attrs={
                    "placeholder": "Banco, exchange o bróker (opcional)",
                    "autocomplete": "off",
                }
            ),
            "notas": forms.Textarea(attrs={"rows": 3, "placeholder": "Detalles opcionales..."}),
        }

    def __init__(self, *args, user: AbstractBaseUser, **kwargs) -> None:
        self.user = user
        super().__init__(*args, **kwargs)
        self.fields["tipo"].queryset = tipos_de_usuario(user)
        if not self.instance.pk:
            self.fields["importe_actual"].initial = CERO
        self.valor_anterior = self.instance.importe_actual if self.instance.pk else None
        self.estado_anterior = self.instance.activo if self.instance.pk else None

    def clean_nombre(self) -> str:
        nombre = self.cleaned_data["nombre"].strip()
        existentes = Activo.objects.filter(usuario=self.user, nombre__iexact=nombre)
        if self.instance.pk:
            existentes = existentes.exclude(pk=self.instance.pk)
        if existentes.exists():
            raise ValidationError("Ya tienes una cuenta o activo con este nombre.")
        return nombre

    def clean(self) -> dict:
        cleaned_data = super().clean()
        tipo = cleaned_data.get("tipo")
        invertido = cleaned_data.get("importe_invertido")
        if tipo and tipo.bloque == TipoActivo.Bloque.EFECTIVO and invertido is not None:
            self.add_error(
                "importe_invertido",
                "El importe invertido solo está disponible para las inversiones.",
            )
        return cleaned_data

    def save(self, commit: bool = True) -> Activo:
        activo = super().save(commit=False)
        activo.usuario = self.user
        activo.bloque = activo.tipo.bloque
        if activo.activo:
            activo.archivado_en = None
        elif self.estado_anterior is not False:
            activo.archivado_en = timezone.localdate()
        if commit:
            activo.save()
            self.save_m2m()
        return activo


class ConfirmarImporteForm(StyledFormMixin, forms.Form):
    """Valor de una fila del formulario rápido de actualización de saldos."""

    importe = forms.DecimalField(
        label="Nuevo valor (EUR)",
        max_digits=12,
        decimal_places=2,
        min_value=CERO,
        localize=True,
        widget=forms.TextInput(
            attrs={
                "inputmode": "decimal",
                "placeholder": "0,00",
                "autocomplete": "off",
            }
        ),
    )
