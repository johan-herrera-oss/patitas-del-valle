import base64
import json
import os
from email import policy
from email.parser import BytesParser
from io import StringIO
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from django.contrib.auth.models import User
from django.core import mail
from django.core.mail import EmailMessage
from django.core.management import CommandError, call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from .email_backends import GmailApiEmailBackend
from .models import Mascota


class FakeResponse:
    def __init__(self, body):
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def read(self):
        return self.body


REGISTRO_VALIDO = {
    "username": "aprendiz",
    "first_name": "Ana",
    "last_name": "Pérez",
    "email": "aprendiz@test.com",
    "email_confirm": "aprendiz@test.com",
    "telefono": "3001234567",
    "direccion": "Carrera 1 # 2-3",
    "barrio": "San Fernando",
    "password1": "CuidadoMascotas123",
    "password2": "CuidadoMascotas123",
}


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class UsuariosTests(TestCase):
    def registrar(self, **cambios):
        datos = {**REGISTRO_VALIDO, **cambios}
        return self.client.post(reverse("registro"), datos)

    def test_registro_verifica_correo_antes_de_iniciar_sesion(self):
        respuesta = self.registrar()
        usuario = User.objects.get(username="aprendiz")

        self.assertEqual(respuesta.status_code, 200)
        self.assertTemplateUsed(respuesta, "usuarios/verificacion_enviada.html")
        self.assertEqual(usuario.first_name, "Ana")
        self.assertEqual(usuario.last_name, "Pérez")
        self.assertEqual(usuario.email, "aprendiz@test.com")
        self.assertEqual(usuario.perfil.telefono, "3001234567")
        self.assertEqual(usuario.perfil.direccion, "Carrera 1 # 2-3")
        self.assertEqual(usuario.perfil.barrio, "San Fernando")
        self.assertFalse(usuario.is_active)
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertTrue(usuario.groups.filter(name="Cliente").exists())
        self.assertEqual(len(mail.outbox), 1)

        intento_login = self.client.post(
            reverse("login"),
            {"username": "aprendiz", "password": "CuidadoMascotas123"},
        )
        self.assertEqual(intento_login.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

        enlace = next(
            linea
            for linea in mail.outbox[0].body.splitlines()
            if "/usuarios/verificar-correo/" in linea
        )
        respuesta_verificacion = self.client.get(urlsplit(enlace).path)
        usuario.refresh_from_db()
        self.assertRedirects(respuesta_verificacion, reverse("login"))
        self.assertTrue(usuario.is_active)

    def test_registro_sin_correo_omite_verificacion_y_activa_cuenta(self):
        respuesta = self.registrar(email="", email_confirm="")
        usuario = User.objects.get(username="aprendiz")

        self.assertRedirects(respuesta, reverse("inicio"))
        self.assertTrue(usuario.is_active)
        self.assertEqual(usuario.email, "")
        self.assertEqual(int(self.client.session["_auth_user_id"]), usuario.id)
        self.assertEqual(mail.outbox, [])

    def test_registro_rechaza_correos_de_confirmacion_distintos(self):
        respuesta = self.registrar(email_confirm="otro@test.com")

        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Los correos electrónicos no coinciden.")
        self.assertFalse(User.objects.exists())
        self.assertEqual(mail.outbox, [])

    def test_registro_no_crea_cuenta_si_falla_el_envio_de_correo(self):
        with self.assertLogs("app_usuarios.views", level="ERROR"):
            with patch(
                "app_usuarios.views.send_mail",
                side_effect=OSError("SMTP no disponible"),
            ):
                respuesta = self.registrar()

        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "no se creó la cuenta")
        self.assertFalse(User.objects.exists())

    def test_registro_informa_si_smtp_no_esta_configurado(self):
        with self.settings(
            EMAIL_BACKEND="django.core.mail.backends.smtp.EmailBackend",
            EMAIL_HOST="",
        ):
            respuesta = self.registrar()

        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "La verificación por correo aún no está configurada.")
        self.assertFalse(User.objects.exists())

    def test_registro_informa_si_gmail_api_no_esta_configurada(self):
        with self.settings(
            EMAIL_BACKEND="app_usuarios.email_backends.GmailApiEmailBackend",
            GMAIL_API_CLIENT_ID="",
            GMAIL_API_CLIENT_SECRET="",
            GMAIL_API_REFRESH_TOKEN="",
            EMAIL_HOST_USER="",
            DEFAULT_FROM_EMAIL="",
        ):
            respuesta = self.registrar()

        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "La verificación por correo aún no está configurada.")
        self.assertFalse(User.objects.exists())

    def test_registro_no_crea_cuenta_si_falla_gmail_api(self):
        with self.settings(
            EMAIL_BACKEND="app_usuarios.email_backends.GmailApiEmailBackend",
            GMAIL_API_CLIENT_ID="client-id",
            GMAIL_API_CLIENT_SECRET="client-secret",
            GMAIL_API_REFRESH_TOKEN="refresh-token",
            EMAIL_HOST_USER="sender@gmail.com",
            DEFAULT_FROM_EMAIL="sender@gmail.com",
        ):
            with self.assertLogs("app_usuarios.views", level="ERROR"):
                with patch(
                    "app_usuarios.email_backends.urlopen",
                    side_effect=OSError("network unavailable"),
                ):
                    respuesta = self.registrar()

        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "no se creó la cuenta")
        self.assertFalse(User.objects.exists())

    def test_gmail_api_backend_refreshes_token_and_sends_encoded_message(self):
        with self.settings(
            GMAIL_API_CLIENT_ID="client-id",
            GMAIL_API_CLIENT_SECRET="client-secret",
            GMAIL_API_REFRESH_TOKEN="refresh-token",
            EMAIL_HOST_USER="sender@gmail.com",
            DEFAULT_FROM_EMAIL="sender@gmail.com",
            EMAIL_TIMEOUT=10,
        ):
            with patch(
                "app_usuarios.email_backends.urlopen",
                side_effect=[
                    FakeResponse(b'{"access_token":"access-token"}'),
                    FakeResponse(b'{"id":"message-id"}'),
                ],
            ) as mocked_urlopen:
                message = EmailMessage(
                    "Asunto de prueba",
                    "Contenido de prueba",
                    "sender@gmail.com",
                    ["recipient@example.com"],
                )
                sent = GmailApiEmailBackend().send_messages([message])

        self.assertEqual(sent, 1)
        token_request = mocked_urlopen.call_args_list[0].args[0]
        self.assertEqual(token_request.full_url, GmailApiEmailBackend.token_url)
        token_body = parse_qs(token_request.data.decode("ascii"))
        self.assertEqual(token_body["grant_type"], ["refresh_token"])
        self.assertEqual(token_body["client_id"], ["client-id"])

        api_request = mocked_urlopen.call_args_list[1].args[0]
        self.assertEqual(api_request.full_url, GmailApiEmailBackend.send_url)
        self.assertEqual(
            api_request.get_header("Authorization"),
            "Bearer access-token",
        )
        raw_message = json.loads(api_request.data.decode("utf-8"))["raw"]
        decoded_message = base64.urlsafe_b64decode(raw_message)
        parsed_message = BytesParser(policy=policy.default).parsebytes(decoded_message)
        self.assertEqual(parsed_message["To"], "recipient@example.com")
        self.assertEqual(parsed_message["From"], "sender@gmail.com")
        self.assertEqual(parsed_message["Subject"], "Asunto de prueba")
        self.assertEqual(parsed_message.get_content().strip(), "Contenido de prueba")

    def test_enlace_invalido_no_activa_la_cuenta(self):
        usuario = User.objects.create_user(
            "pendiente",
            "pendiente@test.com",
            "CuidadoMascotas123",
            is_active=False,
        )
        uid = urlsafe_base64_encode(force_bytes(usuario.pk))

        respuesta = self.client.get(
            reverse("verificar_correo", args=[uid, "token-invalido"])
        )

        usuario.refresh_from_db()
        self.assertRedirects(respuesta, reverse("registro"))
        self.assertFalse(usuario.is_active)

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
        respuesta = self.registrar(email="correo-invalido", email_confirm="correo-invalido")
        self.assertContains(respuesta, "dirección de correo electrónico válida")
        self.assertEqual(User.objects.count(), 0)

        User.objects.create_user("existente", "persona@test.com", "CuidadoMascotas123")
        respuesta = self.registrar(
            email="PERSONA@test.com",
            email_confirm="PERSONA@test.com",
        )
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
