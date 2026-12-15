from datetime import datetime

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from app_catalogo.models import Servicio
from app_usuarios.models import Mascota

from .forms import CitaForm
from .models import Cita


def validar_cita(servicio, mascota, fecha):
    if not mascota:
        return "Primero debes registrar una mascota.", None
    if isinstance(fecha, str):
        try:
            fecha = datetime.strptime(fecha, "%Y-%m-%dT%H:%M")
        except (TypeError, ValueError):
            return "La fecha y hora tienen un formato incorrecto.", None
    if timezone.is_naive(fecha):
        fecha = timezone.make_aware(fecha, timezone.get_current_timezone())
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
    mascotas = Mascota.objects.filter(propietario=request.user)
    form = CitaForm(
        request.POST if request.method == "POST" else None,
        mascotas=mascotas,
    )
    if request.method == "POST" and form.is_valid():
        mascota = form.cleaned_data["mascota"]
        with transaction.atomic():
            servicio = Servicio.objects.select_for_update().get(pk=servicio.pk)
            error, fecha = validar_cita(servicio, mascota, form.cleaned_data["fecha_hora"])
            if error:
                form.add_error("fecha_hora", error)
            else:
                Cita.objects.create(
                    cliente=request.user,
                    mascota=mascota,
                    servicio=servicio,
                    fecha_hora=fecha,
                    observaciones=form.cleaned_data["observaciones"],
                )
                messages.success(request, "Tu cita quedó solicitada.")
                return redirect("mis_citas")
    return render(request, "agenda/agendar.html", {
        "servicio": servicio,
        "mascotas": mascotas,
        "form": form,
    })


@login_required
def mis_citas(request):
    return render(request, "agenda/mis_citas.html", {
        "citas": Cita.objects.filter(cliente=request.user)
    })


@login_required
@require_POST
def cancelar_cita(request, id):
    cita = get_object_or_404(Cita, id=id, cliente=request.user)
    if request.method == "POST":
        if cita.estado in ("SOLICITADA", "CONFIRMADA"):
            cita.estado = "CANCELADA"
            cita.save()
            messages.success(request, "La cita fue cancelada.")
        return redirect("mis_citas")
    return redirect("mis_citas")
