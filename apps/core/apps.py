from django.apps import AppConfig


class CoreConfig(AppConfig):
    name = 'apps.core'
    default_site = "apps.core.admin.CoreAdminSite"
