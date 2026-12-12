from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import Group, User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from .models import Mascota, Perfil


def registro(request):
    if request.method == "POST":
        usuario = request.POST.get("username", "").strip()
        correo = request.POST.get("email", "").strip()
        password = request.POST.get("password", "")
        password2 = request.POST.get("password2", "")
        if not usuario or not correo or not password:
            messages.error(request, "Completa todos los datos.")
        elif password != password2:
            messages.error(request, "Las contraseñas no coinciden.")
        elif User.objects.filter(username=usuario).exists():
            messages.error(request, "Ese nombre de usuario ya existe.")
        elif User.objects.filter(email=correo).exists():
            messages.error(request, "Ese correo ya está registrado.")
        else:
            try:
                validate_email(correo)
            except ValidationError:
                messages.error(request, "Escribe un correo electrónico válido.")
                return render(request, "usuarios/registro.html")
            try:
                validate_password(password)
            except ValidationError as error:
                for texto in error.messages:
                    messages.error(request, texto)
            else:
                nuevo = User.objects.create_user(usuario, correo, password)
                grupo, _ = Group.objects.get_or_create(name="Cliente")
                nuevo.groups.add(grupo)
                login(request, nuevo)
                messages.success(request, "¡Bienvenido a Patitas del Valle!")
                return redirect("inicio")
    return render(request, "usuarios/registro.html")


def iniciar_sesion(request):
    if request.method == "POST":
        usuario = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")
        persona = authenticate(request, username=usuario, password=password)
        if persona is not None:
            login(request, persona)
            siguiente = request.POST.get("next") or request.GET.get("next")
            return redirect(siguiente or "inicio")
        messages.error(request, "Usuario o contraseña incorrectos.")
    return render(request, "usuarios/login.html")


@require_POST
def cerrar_sesion(request):
    logout(request)
    messages.success(request, "Sesión cerrada correctamente.")
    return redirect("inicio")


@login_required
def perfil(request):
    perfil, _ = Perfil.objects.get_or_create(usuario=request.user)
    if request.method == "POST":
        perfil.telefono = request.POST.get("telefono", "").strip()
        perfil.direccion = request.POST.get("direccion", "").strip()
        perfil.save()
        messages.success(request, "Perfil actualizado.")
        return redirect("perfil")
    return render(request, "usuarios/perfil.html", {"perfil": perfil})


@login_required
def nueva_mascota(request):
    if request.method == "POST":
        nombre = request.POST.get("nombre", "").strip()
        especie = request.POST.get("especie", "").strip()
        if not nombre or not especie:
            messages.error(request, "El nombre y la especie son obligatorios.")
        else:
            Mascota.objects.create(
                usuario=request.user,
                nombre=nombre,
                especie=especie,
                raza=request.POST.get("raza", "").strip(),
                observaciones=request.POST.get("observaciones", "").strip(),
            )
            messages.success(request, f"{nombre} fue registrada.")
            return redirect("perfil")
    return render(request, "usuarios/nueva_mascota.html")
