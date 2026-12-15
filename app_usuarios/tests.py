import os
from io import StringIO
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.management import CommandError, call_command
from django.test import TestCase
from django.urls import reverse

from .models import Mascota


REGISTRO_VALIDO = {
    "username": "aprendiz",
    "first_name": "Ana",
    "last_name": "Pérez",
    "email": "aprendiz@test.com",
    "telefono": "3001234567",
    "direccion": "Carrera 1 # 2-3",
    "barrio": "San Fernando",
    "password1": "CuidadoMascotas123",
    "password2": "CuidadoMascotas123",
}


class UsuariosTests(TestCase):
    def registrar(self, **cambios):
        datos = {**REGISTRO_VALIDO, **cambios}
        return self.client.post(reverse("registro"), datos)

    def test_registro_guarda_datos_y_inicia_sesion(self):
        respuesta = self.registrar()
        usuario = User.objects.get(username="aprendiz")

        self.assertRedirects(respuesta, reverse("inicio"))
        self.assertEqual(usuario.first_name, "Ana")
        self.assertEqual(usuario.last_name, "Pérez")
        self.assertEqual(usuario.email, "aprendiz@test.com")
        self.assertEqual(usuario.perfil.telefono, "3001234567")
        self.assertEqual(usuario.perfil.direccion, "Carrera 1 # 2-3")
        self.assertEqual(usuario.perfil.barrio, "San Fernando")
        self.assertEqual(int(self.client.session["_auth_user_id"]), usuario.id)
        self.assertTrue(usuario.groups.filter(name="Cliente").exists())

    def test_registro_rechaza_campos_vacios_o_solo_espacios(self):
        datos = {
            key: "   " if key not in {"password1", "password2"} else ""
            for key in REGISTRO_VALIDO
        }
        respuesta = self.client.post(reverse("registro"), datos)

        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Este campo es obligatorio.")
        self.assertEqual(User.objects.count(), 0)

        respuesta_vacia = self.client.post(reverse("registro"), {})
        self.assertEqual(respuesta_vacia.status_code, 200)
        self.assertContains(respuesta_vacia, "Este campo es obligatorio.")
        self.assertEqual(User.objects.count(), 0)

    def test_registro_rechaza_nombres_y_telefonos_invalidos(self):
        respuesta_nombre = self.registrar(first_name="123456")
        self.assertEqual(respuesta_nombre.status_code, 200)
        self.assertContains(respuesta_nombre, "Escribe un nombre usando letras")
        self.assertEqual(User.objects.count(), 0)

        respuesta_telefono = self.registrar(telefono="30012abc")
        self.assertEqual(respuesta_telefono.status_code, 200)
        self.assertContains(respuesta_telefono, "número celular de 10 dígitos")
        self.assertEqual(User.objects.count(), 0)

    def test_registro_rechaza_correo_invalido_o_duplicado(self):
        respuesta = self.registrar(email="correo-invalido")
        self.assertContains(respuesta, "dirección de correo electrónico válida")
        self.assertEqual(User.objects.count(), 0)

        User.objects.create_user("existente", "persona@test.com", "CuidadoMascotas123")
        respuesta = self.registrar(email="PERSONA@test.com")
        self.assertContains(respuesta, "Ese correo ya está registrado.")
        self.assertEqual(User.objects.count(), 1)

    def test_registro_rechaza_usuario_duplicado_sin_distinguir_mayusculas(self):
        User.objects.create_user("Existente", "existente@test.com", "CuidadoMascotas123")

        respuesta = self.registrar(username="existente")

        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Ya existe un usuario con este nombre.")
        self.assertEqual(User.objects.count(), 1)

    def test_registro_rechaza_contrasenas_distintas(self):
        respuesta = self.registrar(password2="OtraMascota123")

        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Los dos campos de contraseña no coinciden.")
        self.assertEqual(User.objects.count(), 0)

    def test_perfil_exige_sesion(self):
        respuesta = self.client.get(reverse("perfil"))
        self.assertEqual(respuesta.status_code, 302)

    def test_perfil_actualiza_datos_y_rechaza_telefono_invalido(self):
        usuario = User.objects.create_user("cliente", password="Mascotas123")
        self.client.force_login(usuario)

        respuesta_invalida = self.client.post(
            reverse("perfil"),
            {"telefono": "abc", "direccion": "Calle 2", "barrio": "Centro"},
        )
        self.assertEqual(respuesta_invalida.status_code, 200)
        self.assertContains(respuesta_invalida, "número celular de 10 dígitos")

        respuesta = self.client.post(
            reverse("perfil"),
            {"telefono": "3105551234", "direccion": "Calle 2", "barrio": "Centro"},
        )
        usuario.perfil.refresh_from_db()
        self.assertRedirects(respuesta, reverse("perfil"))
        self.assertEqual(usuario.perfil.telefono, "3105551234")
        self.assertEqual(usuario.perfil.barrio, "Centro")

    def test_mascota_valida_guarda_especie_edad_y_propietario(self):
        usuario = User.objects.create_user("tutora", password="Mascotas123")
        self.client.force_login(usuario)

        respuesta = self.client.post(
            reverse("nueva_mascota"),
            {"nombre": "Luna", "especie": "GATO", "raza": "Criolla", "edad_anios": "4"},
        )

        mascota = Mascota.objects.get()
        self.assertRedirects(respuesta, reverse("perfil"))
        self.assertEqual(mascota.propietario, usuario)
        self.assertEqual(mascota.especie, "GATO")
        self.assertEqual(mascota.edad_anios, 4)

    def test_mascota_rechaza_edad_fuera_de_rango_y_especie_desconocida(self):
        usuario = User.objects.create_user("tutora", password="Mascotas123")
        self.client.force_login(usuario)
        datos = {"nombre": "Luna", "especie": "GATO", "edad_anios": "41"}

        respuesta_edad = self.client.post(reverse("nueva_mascota"), datos)
        self.assertEqual(respuesta_edad.status_code, 200)
        self.assertContains(respuesta_edad, "menor o igual a 40")
        self.assertEqual(Mascota.objects.count(), 0)

        datos["edad_anios"] = "4"
        datos["especie"] = "DRAGON"
        respuesta_especie = self.client.post(reverse("nueva_mascota"), datos)
        self.assertEqual(respuesta_especie.status_code, 200)
        self.assertContains(respuesta_especie, "Escoja una opción válida.")
        self.assertEqual(Mascota.objects.count(), 0)

    def test_cierre_sesion_exige_post(self):
        usuario = User.objects.create_user("salida", password="Mascotas123")
        self.client.force_login(usuario)
        respuesta = self.client.get(reverse("logout"))
        self.assertEqual(respuesta.status_code, 405)

    def test_comando_crea_superusuario_y_es_repetible(self):
        variables = {
            "DJANGO_SUPERUSER_USERNAME": "render-admin",
            "DJANGO_SUPERUSER_EMAIL": "render-admin@test.com",
            "DJANGO_SUPERUSER_PASSWORD": "CuidadoMascotas123",
        }
        salida = StringIO()
        with patch.dict(os.environ, variables):
            call_command("ensure_superuser", stdout=salida)
            call_command("ensure_superuser", stdout=salida)

        usuario = User.objects.get(username="render-admin")
        self.assertTrue(usuario.is_superuser)
        self.assertIn("Superuser already exists.", salida.getvalue())

    def test_comando_superusuario_falla_si_faltan_variables(self):
        variables = {
            "DJANGO_SUPERUSER_USERNAME": "",
            "DJANGO_SUPERUSER_EMAIL": "",
            "DJANGO_SUPERUSER_PASSWORD": "",
        }
        with patch.dict(os.environ, variables):
            with self.assertRaises(CommandError):
                call_command("ensure_superuser")
