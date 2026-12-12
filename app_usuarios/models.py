from django.conf import settings
from django.db import models


class Perfil(models.Model):
    usuario = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="perfil")
    telefono = models.CharField("Teléfono", max_length=20, blank=True)
    direccion = models.CharField("Dirección", max_length=200, blank=True)

    def __str__(self):
        return f"Perfil de {self.usuario.username}"


class Mascota(models.Model):
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="mascotas")
    nombre = models.CharField("Nombre", max_length=80)
    especie = models.CharField("Especie", max_length=40)
    raza = models.CharField("Raza", max_length=80, blank=True)
    fecha_nacimiento = models.DateField("Fecha de nacimiento", null=True, blank=True)
    observaciones = models.TextField("Observaciones", blank=True)

    class Meta:
        verbose_name = "Mascota"
        verbose_name_plural = "Mascotas"

    def __str__(self):
        return f"{self.nombre} ({self.especie})"


