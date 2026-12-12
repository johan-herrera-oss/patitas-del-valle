from datetime import datetime

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from app_catalogo.models import Servicio
from app_usuarios.models import Mascota

from .models import Cita


def validar_cita(servicio, mascota, fecha_texto):
    if not mascota:
        return "Primero debes registrar una mascota.", None
    try:
        fecha = timezone.make_aware(datetime.strptime(fecha_texto, "%Y-%m-%dT%H:%M"), timezone.get_current_timezone())
    except (TypeError, ValueError):
        return "La fecha y hora tienen un formato incorrecto.", None
    if fecha.date().weekday() == 6:
        return "Los domingos no tenemos atención.", None
    if fecha.minute not in (0, 30):
        return "Las citas comienzan cada 30 minutos.", None
    if fecha.date().weekday() == 5 and fecha.hour >= 12:
        return "Los sábados atendemos hasta las 12:00 m.", None
    if fecha.hour < 8 or fecha.hour > 17 or (fecha.hour == 17 and fecha.minute > 0):
        return "El horario es de 8:00 a. m. a 5:00 p. m.", None
    if fecha <= timezone.now():
        return "La cita debe ser para una fecha futura.", None
    if Cita.objects.filter(servicio=servicio, fecha_hora=fecha, estado__in=["SOLICITADA", "CONFIRMADA"]).exists():
        return "Ese horario ya está reservado.", None
    return None, fecha


@login_required
def agendar(request, servicio_id):
    servicio = get_object_or_404(Servicio, id=servicio_id, activo=True)
    mascotas = Mascota.objects.filter(usuario=request.user)
    if request.method == "POST":
        mascota_id = request.POST.get("mascota")
        mascota = mascotas.filter(id=mascota_id).first()
        error, fecha = validar_cita(servicio, mascota, request.POST.get("fecha_hora", ""))
        if error:
            messages.error(request, error)
        else:
            Cita.objects.create(
                usuario=request.user,
                mascota=mascota,
                servicio=servicio,
                fecha_hora=fecha,
                notas=request.POST.get("notas", "").strip(),
            )
            messages.success(request, "Tu cita quedó solicitada.")
            return redirect("mis_citas")
    return render(request, "agenda/agendar.html", {"servicio": servicio, "mascotas": mascotas})


@login_required
def mis_citas(request):
    return render(request, "agenda/mis_citas.html", {
        "citas": Cita.objects.filter(usuario=request.user)
    })


@login_required
@require_POST
def cancelar_cita(request, id):
    cita = get_object_or_404(Cita, id=id, usuario=request.user)
    if request.method == "POST":
        if cita.estado in ("SOLICITADA", "CONFIRMADA"):
            cita.estado = "CANCELADA"
            cita.save()
            messages.success(request, "La cita fue cancelada.")
        return redirect("mis_citas")
    return redirect("mis_citas")
