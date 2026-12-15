from datetime import datetime, timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from app_catalogo.models import Servicio
from app_usuarios.models import Mascota
from .models import Cita


def proxima_fecha(dia_semana, hora=10, minuto=0):
    fecha = timezone.localdate() + timedelta(days=1)
    while fecha.weekday() != dia_semana:
        fecha += timedelta(days=1)
    return fecha.strftime("%Y-%m-%d") + f"T{hora:02d}:{minuto:02d}"


class AgendaTests(TestCase):
    def setUp(self):
        self.usuario = User.objects.create_user("cliente", "cliente@test.com", "Mascotas123")
        self.otra_persona = User.objects.create_user("otra", "otra@test.com", "Mascotas123")
        self.servicio = Servicio.objects.create(
            nombre="Veterinaria",
            tipo="VETERINARIA",
            descripcion="Revisión clínica",
            duracion_minutos=30,
            precio="70000",
        )
        self.mascota = Mascota.objects.create(
            propietario=self.usuario,
            nombre="Luna",
            especie="GATO",
            edad_anios=4,
        )

    def solicitar(self, fecha, mascota=None):
        return self.client.post(
            reverse("agendar", args=[self.servicio.id]),
            {
                "mascota": mascota or self.mascota.id,
                "fecha_hora": fecha,
                "observaciones": "Revisión general",
            },
        )

    def test_agenda_exige_sesion(self):
        respuesta = self.client.get(reverse("agendar", args=[self.servicio.id]))
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn("login", respuesta.url)

    def test_cliente_agenda_cita_con_mascota_propia(self):
        self.client.force_login(self.usuario)

        respuesta = self.solicitar(proxima_fecha(1))

        cita = Cita.objects.get()
        self.assertRedirects(respuesta, reverse("mis_citas"))
        self.assertEqual(cita.cliente, self.usuario)
        self.assertEqual(cita.mascota, self.mascota)
        self.assertEqual(cita.observaciones, "Revisión general")

    def test_rechaza_mascota_de_otro_usuario(self):
        otra_mascota = Mascota.objects.create(
            propietario=self.otra_persona,
            nombre="Toby",
            especie="PERRO",
            edad_anios=2,
        )
        self.client.force_login(self.usuario)

        respuesta = self.solicitar(proxima_fecha(1), mascota=otra_mascota.id)

        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Escoja una opción válida.")
        self.assertFalse(Cita.objects.exists())

    def test_rechaza_domingo_hora_fuera_de_rango_y_minutos_invalidos(self):
        self.client.force_login(self.usuario)
        casos = (
            (proxima_fecha(6), "Los domingos"),
            (proxima_fecha(1, hora=7), "El horario es"),
            (proxima_fecha(1, hora=10, minuto=15), "cada 30 minutos"),
            (proxima_fecha(5, hora=12), "sábados atendemos"),
        )
        for fecha, error in casos:
            with self.subTest(fecha=fecha):
                respuesta = self.solicitar(fecha)
                self.assertEqual(respuesta.status_code, 200)
                self.assertContains(respuesta, error)
                self.assertFalse(Cita.objects.exists())

    def test_rechaza_fecha_pasada(self):
        self.client.force_login(self.usuario)
        fecha = (timezone.localtime() - timedelta(days=7)).replace(
            hour=10,
            minute=0,
            second=0,
            microsecond=0,
        )
        while fecha.weekday() == 6:
            fecha -= timedelta(days=1)
        fecha_texto = fecha.strftime("%Y-%m-%dT%H:%M")

        respuesta = self.solicitar(fecha_texto)

        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "La cita debe ser para una fecha futura.")
        self.assertFalse(Cita.objects.exists())

    def test_no_permite_dos_citas_activas_en_el_mismo_servicio_y_horario(self):
        self.client.force_login(self.usuario)
        fecha = proxima_fecha(1)
        primera = self.solicitar(fecha)
        self.assertEqual(primera.status_code, 302)

        respuesta = self.solicitar(fecha)

        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Ese horario ya está reservado.")
        self.assertEqual(Cita.objects.count(), 1)

    def test_cita_cancelada_libera_el_horario(self):
        fecha = timezone.make_aware(
            datetime.strptime(proxima_fecha(1), "%Y-%m-%dT%H:%M")
        )
        Cita.objects.create(
            cliente=self.usuario,
            mascota=self.mascota,
            servicio=self.servicio,
            fecha_hora=fecha,
            estado="CANCELADA",
        )
        self.client.force_login(self.otra_persona)

        respuesta = self.client.post(
            reverse("agendar", args=[self.servicio.id]),
            {
                "mascota": Mascota.objects.create(
                    propietario=self.otra_persona,
                    nombre="Max",
                    especie="PERRO",
                    edad_anios=1,
                ).id,
                "fecha_hora": proxima_fecha(1),
            },
        )

        self.assertRedirects(respuesta, reverse("mis_citas"))
        self.assertEqual(Cita.objects.count(), 2)

    def test_cancelar_cita_exige_post_y_no_permite_citas_ajenas(self):
        self.client.force_login(self.usuario)
        respuesta_get = self.client.get(reverse("cancelar_cita", args=[999]))
        self.assertEqual(respuesta_get.status_code, 405)

        fecha = timezone.make_aware(
            datetime.strptime(proxima_fecha(1), "%Y-%m-%dT%H:%M")
        )
        cita = Cita.objects.create(
            cliente=self.otra_persona,
            mascota=Mascota.objects.create(
                propietario=self.otra_persona,
                nombre="Max",
                especie="PERRO",
                edad_anios=1,
            ),
            servicio=self.servicio,
            fecha_hora=fecha,
        )
        respuesta_ajena = self.client.post(reverse("cancelar_cita", args=[cita.id]))
        self.assertEqual(respuesta_ajena.status_code, 404)
        cita.refresh_from_db()
        self.assertEqual(cita.estado, "SOLICITADA")
