from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import Group
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from .forms import MascotaForm, PerfilForm, RegistroForm
from .models import Perfil


def registro(request):
    if request.user.is_authenticated:
        return redirect("inicio")
    form = RegistroForm(request.POST if request.method == "POST" else None)
    if request.method == "POST":
        if form.is_valid():
            nuevo = form.save()
            grupo, _ = Group.objects.get_or_create(name="Cliente")
            nuevo.groups.add(grupo)
            login(request, nuevo)
            messages.success(request, "¡Bienvenido a Patitas del Valle!")
            return redirect("inicio")
    return render(request, "usuarios/registro.html", {"form": form})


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
