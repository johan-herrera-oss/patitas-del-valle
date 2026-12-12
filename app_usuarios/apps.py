from django.apps import AppConfig


class AppUsuariosConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'app_usuarios'

    def ready(self):
        from django.contrib.auth.models import User
        from django.db.models.signals import post_save
        from django.dispatch import receiver

        @receiver(post_save, sender=User)
        def crear_perfil(sender, instance, created, **kwargs):
            if created:
                from .models import Perfil
                Perfil.objects.get_or_create(usuario=instance)
