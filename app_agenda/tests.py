from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from app_catalogo.models import Servicio


class AgendaTests(TestCase):
    def setUp(self):
        self.usuario = User.objects.create_user("cliente", "cliente@test.com", "Mascotas123")
        self.servicio = Servicio.objects.create(
            nombre="Veterinaria",
            descripcion="Revisión clínica",
            duracion_minutos=30,
            precio="70000",
        )

    def test_agenda_exige_sesion(self):
        respuesta = self.client.get(reverse("agendar", args=[self.servicio.id]))
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn("login", respuesta.url)

    def test_cancelar_cita_exige_post(self):
        self.client.force_login(self.usuario)
        respuesta = self.client.get(reverse("cancelar_cita", args=[999]))
        self.assertEqual(respuesta.status_code, 405)
