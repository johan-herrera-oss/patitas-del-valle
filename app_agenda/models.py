from django.conf import settings
from django.db import models
from django.db.models import Q

from app_catalogo.models import Servicio
from app_usuarios.models import Mascota


class Cita(models.Model):
    ESTADOS = [
        ("SOLICITADA", "Solicitada"),
        ("CONFIRMADA", "Confirmada"),
        ("CANCELADA", "Cancelada"),
        ("REALIZADA", "Realizada"),
    ]
    cliente = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="citas")
    mascota = models.ForeignKey(Mascota, on_delete=models.CASCADE, related_name="citas")
    servicio = models.ForeignKey(Servicio, on_delete=models.PROTECT)
    fecha_hora = models.DateTimeField()
    estado = models.CharField(max_length=10, choices=ESTADOS, default="SOLICITADA")
    observaciones = models.TextField(blank=True)
    creada_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["fecha_hora"]
        constraints = [
            models.CheckConstraint(
                condition=Q(estado__in=["SOLICITADA", "CONFIRMADA", "CANCELADA", "REALIZADA"]),
                name="cita_estado_valido",
            ),
        ]

    def __str__(self):
        return f"{self.servicio} · {self.mascota.nombre} · {self.fecha_hora:%d/%m/%Y %H:%M}"
