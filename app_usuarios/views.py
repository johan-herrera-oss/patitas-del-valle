import logging
import smtplib

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import Group
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.db import transaction
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from django.views.decorators.http import require_POST

from .email_backends import GmailApiEmailBackend
from .forms import MascotaForm, PerfilForm, RegistroForm
from .models import Perfil


User = get_user_model()
logger = logging.getLogger(__name__)


def _enviar_verificacion_correo(request, usuario):
    uid = urlsafe_base64_encode(force_bytes(usuario.pk))
    token = default_token_generator.make_token(usuario)
    enlace = request.build_absolute_uri(
        reverse("verificar_correo", args=[uid, token])
    )
    mensaje = (
        f"Hola {usuario.first_name},\n\n"
        "Para activar tu cuenta en Patitas del Valle, confirma tu correo abriendo este enlace:\n"
        f"{enlace}\n\n"
        "El enlace vence en tres días. Si no solicitaste esta cuenta, puedes ignorar este mensaje."
    )
    enviados = send_mail(
        "Confirma tu correo electrónico · Patitas del Valle",
        mensaje,
        settings.DEFAULT_FROM_EMAIL,
        [usuario.email],
        fail_silently=False,
    )
    if enviados != 1:
        raise OSError("El servidor de correo no aceptó el mensaje.")


def registro(request):
    if request.user.is_authenticated:
        return redirect("inicio")
    form = RegistroForm(request.POST if request.method == "POST" else None)
    if request.method == "POST":
        if form.is_valid():
            correo = form.cleaned_data["email"]
            if (
                correo
                and settings.EMAIL_BACKEND
                == "app_usuarios.email_backends.GmailApiEmailBackend"
                and not GmailApiEmailBackend.is_configured()
            ):
                form.add_error(
                    None,
                    "La verificación por correo aún no está configurada. "
                    "Puedes registrarte sin correo o intentarlo más tarde.",
                )
                return render(request, "usuarios/registro.html", {"form": form})
            if (
                correo
                and settings.EMAIL_BACKEND
                == "django.core.mail.backends.smtp.EmailBackend"
                and (
                    not settings.EMAIL_HOST
                    or not settings.DEFAULT_FROM_EMAIL
                    or settings.DEFAULT_FROM_EMAIL.endswith("@localhost")
                )
            ):
                form.add_error(
                    None,
                    "La verificación por correo aún no está configurada. "
                    "Puedes registrarte sin correo o intentarlo más tarde.",
                )
                return render(request, "usuarios/registro.html", {"form": form})
            try:
                with transaction.atomic():
                    nuevo = form.save(is_active=not bool(correo))
                    grupo, _ = Group.objects.get_or_create(name="Cliente")
                    nuevo.groups.add(grupo)
                    if correo:
                        _enviar_verificacion_correo(request, nuevo)
            except (OSError, smtplib.SMTPException):
                logger.exception("No se pudo enviar el correo de verificación.")
                form.add_error(
                    None,
                    "No pudimos enviar el correo de verificación. "
                    "Revisa la dirección o inténtalo más tarde; no se creó la cuenta.",
                )
                return render(request, "usuarios/registro.html", {"form": form})
            if correo:
                return render(
                    request,
                    "usuarios/verificacion_enviada.html",
                    {"email": correo},
                )
            login(request, nuevo)
            messages.success(request, "¡Bienvenido a Patitas del Valle!")
            return redirect("inicio")
    return render(request, "usuarios/registro.html", {"form": form})


def verificar_correo(request, uidb64, token):
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        usuario = User.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        usuario = None

    if (
        usuario is not None
        and usuario.email
        and default_token_generator.check_token(usuario, token)
    ):
        if usuario.is_active:
            messages.info(request, "Ese correo ya estaba confirmado.")
        else:
            usuario.is_active = True
            usuario.save(update_fields=["is_active"])
            messages.success(request, "Correo confirmado. Ya puedes iniciar sesión.")
        return redirect("login")

    messages.error(request, "El enlace de verificación no es válido o ya venció.")
    return redirect("registro")


def iniciar_sesion(request):
    if request.method == "POST":
        usuario = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")
        persona = authenticate(request, username=usuario, password=password)
        if persona is not None:
            login(request, persona)
            siguiente = request.POST.get("next") or request.GET.get("next")
            return redirect(siguiente or "inicio")
        messages.error(
            request,
            "Usuario o contraseña incorrectos. Si te registraste con correo, "
            "confírmalo antes de ingresar.",
        )
    return render(request, "usuarios/login.html")


@require_POST
def cerrar_sesion(request):
    logout(request)
    messages.success(request, "Sesión cerrada correctamente.")
    return redirect("inicio")


@login_required
def perfil(request):
    perfil, _ = Perfil.objects.get_or_create(usuario=request.user)
    form = PerfilForm(
        request.POST if request.method == "POST" else None,
        instance=perfil,
    )
    if request.method == "POST":
        if form.is_valid():
            form.save()
            messages.success(request, "Perfil actualizado.")
            return redirect("perfil")
    return render(request, "usuarios/perfil.html", {"perfil": perfil, "form": form})


@login_required
def nueva_mascota(request):
    form = MascotaForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        mascota = form.save(commit=False)
        mascota.propietario = request.user
        mascota.save()
        messages.success(request, f"{mascota.nombre} fue registrada.")
        return redirect("perfil")
    return render(request, "usuarios/nueva_mascota.html", {"form": form})
