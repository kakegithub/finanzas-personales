"""Formularios de autenticación y registro."""

from __future__ import annotations

from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from apps.core.forms import StyledFormMixin

from .models import Usuario


class LoginForm(StyledFormMixin, AuthenticationForm):
    """Formulario de acceso con textos y estilos propios."""

    username = forms.CharField(
        label="Usuario",
        widget=forms.TextInput(
            attrs={
                "autofocus": True,
                "autocomplete": "username",
                "placeholder": "tu_usuario",
            }
        ),
    )
    password = forms.CharField(
        label="Contraseña",
        strip=False,
        widget=forms.PasswordInput(
            attrs={"autocomplete": "current-password", "placeholder": "••••••••"}
        ),
    )
    error_messages = {
        "invalid_login": "El usuario o la contraseña no son correctos.",
        "inactive": "Esta cuenta está desactivada.",
    }

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.fields["password"].widget.attrs["class"] += " pr-11"


class RegistroForm(StyledFormMixin, UserCreationForm):
    """Alta de usuario con nombre, usuario, email y contraseña."""

    class Meta(UserCreationForm.Meta):
        model = Usuario
        fields = ("first_name", "username", "email")
        labels = {
            "first_name": "Nombre",
            "username": "Nombre de usuario",
            "email": "Correo electrónico",
        }
        help_texts = {
            "username": "Letras, números y los caracteres @ . + - _",
        }
        widgets = {
            "first_name": forms.TextInput(attrs={"autocomplete": "given-name"}),
            "username": forms.TextInput(attrs={"autocomplete": "username"}),
            "email": forms.EmailInput(attrs={"autocomplete": "email"}),
        }

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.fields["username"].help_text = "Letras, números y los caracteres @ . + - _"
        self.fields["email"].help_text = "Lo usaremos solo para identificarte."
        self.fields["password1"].label = "Contraseña"
        self.fields[
            "password1"
        ].help_text = "Mínimo 8 caracteres. Evita contraseñas demasiado comunes o numéricas."
        self.fields["password1"].widget.attrs["autocomplete"] = "new-password"
        self.fields["password1"].widget.attrs["class"] += " pr-11"
        self.fields["password2"].label = "Repite la contraseña"
        self.fields["password2"].widget.attrs["autocomplete"] = "new-password"
        self.fields["password2"].widget.attrs["class"] += " pr-11"

    def clean_email(self) -> str:
        email = self.cleaned_data["email"].strip().lower()
        if Usuario.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Ya existe una cuenta con este correo electrónico.")
        return email
