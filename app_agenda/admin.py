from django.contrib import admin

from .models import Cita


@admin.register(Cita)
class CitaAdmin(admin.ModelAdmin):
    list_display = ("servicio", "mascota", "usuario", "fecha_hora", "estado")
    list_filter = ("estado", "servicio", "fecha_hora")
    search_fields = ("mascota__nombre", "usuario__username")
