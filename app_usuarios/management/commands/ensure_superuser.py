import os

from django.contrib.auth import get_user_model
from django.core.management import BaseCommand, CommandError, call_command


class Command(BaseCommand):
    help = "Create the configured superuser when it does not already exist."

    def handle(self, *args, **options):
        variables = (
            "DJANGO_SUPERUSER_USERNAME",
            "DJANGO_SUPERUSER_EMAIL",
            "DJANGO_SUPERUSER_PASSWORD",
        )
        missing = [name for name in variables if not os.environ.get(name)]
        if missing:
            raise CommandError(f"Configura estas variables de entorno: {', '.join(missing)}.")

        User = get_user_model()
        username = os.environ["DJANGO_SUPERUSER_USERNAME"]
        existing = User._default_manager.filter(username__iexact=username).first()
        if existing:
            if not existing.is_superuser:
                raise CommandError("El usuario configurado ya existe y no es superusuario.")
            self.stdout.write(self.style.SUCCESS("Superuser already exists."))
            return

        call_command("createsuperuser", interactive=False)
