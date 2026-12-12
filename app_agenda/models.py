from django.conf import settings
from django.db import models

from app_catalogo.models import Servicio
from app_usuarios.models import Mascota


class Cita(models.Model):
    ESTADOS = [
        ("SOLICITADA", "Solicitada"),
        ("CONFIRMADA", "Confirmada"),
        ("CANCELADA", "Cancelada"),
        ("ATENDIDA", "Atendida"),
    ]
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="citas")
    mascota = models.ForeignKey(Mascota, on_delete=models.CASCADE, related_name="citas")
    servicio = models.ForeignKey(Servicio, on_delete=models.PROTECT)
    fecha_hora = models.DateTimeField()
    estado = models.CharField(max_length=20, choices=ESTADOS, default="SOLICITADA")
    notas = models.TextField(blank=True)
    creada = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["fecha_hora"]

    def __str__(self):
        return f"{self.servicio} · {self.mascota.nombre} · {self.fecha_hora:%d/%m/%Y %H:%M}"
