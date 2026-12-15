import base64
import json
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from django.conf import settings
from django.core.mail.backends.base import BaseEmailBackend


class GmailApiEmailBackend(BaseEmailBackend):
    token_url = "https://oauth2.googleapis.com/token"
    send_url = "https://gmail.googleapis.com/gmail/v1/users/me/messages/send"

    @staticmethod
    def is_configured():
        return all(
            (
                settings.GMAIL_API_CLIENT_ID,
                settings.GMAIL_API_CLIENT_SECRET,
                settings.GMAIL_API_REFRESH_TOKEN,
                settings.EMAIL_HOST_USER,
                settings.DEFAULT_FROM_EMAIL,
            )
        )

    def send_messages(self, email_messages):
        if not self.is_configured():
            raise OSError("Falta configurar la autenticación de Gmail API.")

        sent = 0
        for email_message in email_messages:
            if not email_message.recipients():
                continue
            try:
                self._send_message(email_message)
            except (OSError, ValueError):
                if not self.fail_silently:
                    raise
            else:
                sent += 1
        return sent

    def _send_message(self, email_message):
        token_data = self._post_json(
            self.token_url,
            urlencode(
                {
                    "client_id": settings.GMAIL_API_CLIENT_ID,
                    "client_secret": settings.GMAIL_API_CLIENT_SECRET,
                    "refresh_token": settings.GMAIL_API_REFRESH_TOKEN,
                    "grant_type": "refresh_token",
                }
            ).encode("ascii"),
            {"Content-Type": "application/x-www-form-urlencoded"},
        )
        access_token = token_data.get("access_token")
        if not isinstance(access_token, str) or not access_token:
            raise OSError("Google OAuth no devolvió un token de acceso.")

        raw_message = base64.urlsafe_b64encode(
            email_message.message().as_bytes()
        ).decode("ascii")
        request = Request(
            self.send_url,
            data=json.dumps({"raw": raw_message}).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        with urlopen(request, timeout=settings.EMAIL_TIMEOUT) as response:
            response.read()

    def _post_json(self, url, data, headers):
        request = Request(url, data=data, headers=headers, method="POST")
        with urlopen(request, timeout=settings.EMAIL_TIMEOUT) as response:
            try:
                result = json.loads(response.read().decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as error:
                raise OSError("Google devolvió una respuesta JSON no válida.") from error
        if not isinstance(result, dict):
            raise OSError("Google devolvió una respuesta inesperada.")
        return result
