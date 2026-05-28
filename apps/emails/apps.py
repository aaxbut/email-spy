from django.apps import AppConfig


class EmailConfig(AppConfig):
    name = 'apps.emails'

    def ready(self):
        from . import tasks  # noqa
