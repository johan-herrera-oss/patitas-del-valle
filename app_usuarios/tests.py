from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse


class UsuariosTests(TestCase):
    def test_registro_crea_usuario(self):
        respuesta = self.client.post(reverse("registro"), {
            "username": "aprendiz",
            "email": "aprendiz@test.com",
            "password": "CuidadoMascotas123",
            "password2": "CuidadoMascotas123",
        })
        self.assertEqual(respuesta.status_code, 302)
        self.assertTrue(User.objects.filter(username="aprendiz").exists())

    def test_perfil_exige_sesion(self):
        respuesta = self.client.get(reverse("perfil"))
        self.assertEqual(respuesta.status_code, 302)

    def test_perfil_guarda_telefono_y_direccion(self):
        usuario = User.objects.create_user("perfil", "perfil@test.com", "Mascotas123")
        self.client.force_login(usuario)
        respuesta = self.client.post(reverse("perfil"), {
            "telefono": "3001234567",
            "direccion": "Calle 10 # 20-30",
        })
        usuario.refresh_from_db()
        self.assertRedirects(respuesta, reverse("perfil"))
        self.assertEqual(usuario.perfil.telefono, "3001234567")
        self.assertEqual(usuario.perfil.direccion, "Calle 10 # 20-30")

    def test_registro_crea_perfil_automaticamente(self):
        self.client.post(reverse("registro"), {
            "username": "nuevo",
            "email": "nuevo@test.com",
            "password": "CuidadoMascotas123",
            "password2": "CuidadoMascotas123",
        })
        usuario = User.objects.get(username="nuevo")
        self.assertTrue(hasattr(usuario, "perfil"))

    def test_cierre_sesion_exige_post(self):
        usuario = User.objects.create_user("salida", "salida@test.com", "Mascotas123")
        self.client.force_login(usuario)
        respuesta = self.client.get(reverse("logout"))
        self.assertEqual(respuesta.status_code, 405)

    def test_registro_rechaza_correo_invalido(self):
        respuesta = self.client.post(reverse("registro"), {
            "username": "correo-malo",
            "email": "correo-invalido",
            "password": "CuidadoMascotas123",
            "password2": "CuidadoMascotas123",
        })
        self.assertContains(respuesta, "correo electrónico válido")

    def test_registro_rechaza_contrasenas_distintas(self):
        respuesta = self.client.post(reverse("registro"), {
            "username": "contrasena-distinta",
            "email": "distinta@test.com",
            "password": "CuidadoMascotas123",
            "password2": "OtraMascota123",
        })
        self.assertContains(respuesta, "Las contraseñas no coinciden.")
        self.assertFalse(User.objects.filter(username="contrasena-distinta").exists())

    def test_registro_rechaza_nombre_de_usuario_duplicado(self):
        User.objects.create_user("existente", "existente@test.com", "Mascotas123")
        respuesta = self.client.post(reverse("registro"), {
            "username": "existente",
            "email": "nuevo@test.com",
            "password": "CuidadoMascotas123",
            "password2": "CuidadoMascotas123",
        })
        self.assertContains(respuesta, "Ese nombre de usuario ya existe.")
        self.assertEqual(User.objects.count(), 1)

    def test_registro_rechaza_correo_duplicado(self):
        User.objects.create_user("existente", "existente@test.com", "Mascotas123")
        respuesta = self.client.post(reverse("registro"), {
            "username": "nuevo",
            "email": "existente@test.com",
            "password": "CuidadoMascotas123",
            "password2": "CuidadoMascotas123",
        })
        self.assertContains(respuesta, "Ese correo ya está registrado.")
        self.assertEqual(User.objects.count(), 1)
