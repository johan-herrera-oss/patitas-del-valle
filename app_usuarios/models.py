from django.conf import settings
from django.core.validators import MaxValueValidator
from django.db import models
from django.db.models import Q


class Perfil(models.Model):
    usuario = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="perfil")
    telefono = models.CharField("Teléfono", max_length=20, blank=True)
    direccion = models.CharField("Dirección", max_length=200, blank=True)
    barrio = models.CharField("Barrio", max_length=80, blank=True)

    def __str__(self):
        return f"Perfil de {self.usuario.username}"


class Mascota(models.Model):
    ESPECIES = [
        ("PERRO", "Perro"),
        ("GATO", "Gato"),
        ("OTRA", "Otra"),
    ]

    propietario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="mascotas")
    nombre = models.CharField("Nombre", max_length=80)
    especie = models.CharField("Especie", max_length=5, choices=ESPECIES, default="PERRO")
    raza = models.CharField("Raza", max_length=80, blank=True)
    edad_anios = models.PositiveSmallIntegerField(
        "Edad (años)",
        default=1,
        validators=[MaxValueValidator(40)],
    )
    fecha_nacimiento = models.DateField("Fecha de nacimiento", null=True, blank=True)
    observaciones = models.TextField("Observaciones", blank=True)

    class Meta:
        verbose_name = "Mascota"
        verbose_name_plural = "Mascotas"
        constraints = [
            models.CheckConstraint(
                condition=Q(edad_anios__gte=0) & Q(edad_anios__lte=40),
                name="mascota_edad_entre_0_y_40",
            ),
            models.CheckConstraint(
                condition=Q(especie__in=["PERRO", "GATO", "OTRA"]),
                name="mascota_especie_valida",
            ),
        ]

    def __str__(self):
        return f"{self.nombre} ({self.get_especie_display()})"


