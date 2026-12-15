from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator

from .models import Mascota, Perfil


User = get_user_model()
VALIDAR_NOMBRE = RegexValidator(
    regex=r"^[A-Za-zÀ-ÖØ-öø-ÿ]+(?:[ '\-][A-Za-zÀ-ÖØ-öø-ÿ]+)*$",
    message="Escribe un nombre usando letras, espacios, apóstrofos o guiones.",
)


class RegistroForm(UserCreationForm):
    first_name = forms.CharField(
        label="Nombre",
        max_length=150,
        validators=[VALIDAR_NOMBRE],
    )
    last_name = forms.CharField(
        label="Apellido",
        max_length=150,
        validators=[VALIDAR_NOMBRE],
    )
    email = forms.EmailField(label="Correo electrónico", required=False)
    email_confirm = forms.EmailField(
        label="Confirma tu correo electrónico",
        required=False,
    )
    telefono = forms.RegexField(
        label="Teléfono",
        regex=r"^\d{10}$",
        error_messages={"invalid": "Escribe un número celular de 10 dígitos."},
    )
    direccion = forms.CharField(label="Dirección", max_length=200)
    barrio = forms.CharField(label="Barrio", max_length=80)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = (
            "username",
            "first_name",
            "last_name",
            "email",
            "telefono",
            "direccion",
            "barrio",
            "password1",
            "password2",
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.order_fields((
            "username",
            "first_name",
            "last_name",
            "email",
            "email_confirm",
            "telefono",
            "direccion",
            "barrio",
            "password1",
            "password2",
        ))

    def clean(self):
        cleaned_data = super().clean()
        email = (cleaned_data.get("email") or "").strip()
        email_confirm = (cleaned_data.get("email_confirm") or "").strip()
        if email.casefold() != email_confirm.casefold():
            self.add_error("email_confirm", "Los correos electrónicos no coinciden.")
        return cleaned_data

    def clean_email(self):
        email = self.cleaned_data["email"].strip()
        if email and User.objects.filter(email__iexact=email).exists():
            raise ValidationError("Ese correo ya está registrado.")
        return email

    def save(self, commit=True, is_active=True):
        usuario = super().save(commit=False)
        usuario.first_name = self.cleaned_data["first_name"]
        usuario.last_name = self.cleaned_data["last_name"]
        usuario.email = self.cleaned_data["email"]
        usuario.is_active = is_active
        if commit:
            usuario.save()
            perfil, _ = Perfil.objects.get_or_create(usuario=usuario)
            perfil.telefono = self.cleaned_data["telefono"]
            perfil.direccion = self.cleaned_data["direccion"]
            perfil.barrio = self.cleaned_data["barrio"]
            perfil.save()
        return usuario


class PerfilForm(forms.ModelForm):
    telefono = forms.RegexField(
        label="Teléfono",
        regex=r"^\d{10}$",
        required=False,
        error_messages={"invalid": "Escribe un número celular de 10 dígitos."},
    )

    class Meta:
        model = Perfil
        fields = ("telefono", "direccion", "barrio")


class MascotaForm(forms.ModelForm):
    nombre = forms.CharField(label="Nombre", max_length=60)
    raza = forms.CharField(label="Raza", max_length=60, required=False)

    class Meta:
        model = Mascota
        fields = ("nombre", "especie", "raza", "edad_anios")
        labels = {
            "nombre": "Nombre",
            "especie": "Especie",
            "raza": "Raza",
            "edad_anios": "Edad (años)",
        }

    def clean_nombre(self):
        nombre = self.cleaned_data["nombre"].strip()
        if not any(caracter.isalpha() for caracter in nombre):
            raise ValidationError("El nombre debe contener al menos una letra.")
        return nombre
