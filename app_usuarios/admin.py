from django.contrib import admin

from .models import Mascota, Perfil


@admin.register(Perfil)
class PerfilAdmin(admin.ModelAdmin):
    list_display = ("usuario", "telefono", "direccion")
    search_fields = ("usuario__username", "usuario__email", "telefono")


@admin.register(Mascota)
class MascotaAdmin(admin.ModelAdmin):
    list_display = ("nombre", "especie", "raza", "usuario")
    list_filter = ("especie",)
    search_fields = ("nombre", "raza", "usuario__username")
