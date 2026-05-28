from allauth.account.models import EmailAddress
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin
from django.urls import re_path

from apps.core.views import BackUploadCreativesAllView

User = get_user_model()

class CoreAdminSite(admin.AdminSite):
    site_header = "EMAIL SPY"
    def get_urls(self):
        urls = super().get_urls()
        my_urls = [
            re_path(
                r"^upload-campaign/$",
                BackUploadCreativesAllView.as_view(),
                name='upload-campaign')
        ]
        return my_urls + urls

    def get_app_list(self, request, app_label=None):
        app_list = super().get_app_list(request)
        app_list += [
            {
                "name": "Upload campaign",
                "app_label": "upload_campaign",
                # "app_url": "/admin/test_view",
                "models": [
                    {
                        "name": "Upload campaign",
                        "object_name": "upload_campaign",
                        "admin_url": "/internal/admin/upload-campaign",
                        "view_only": True,
                    }
                ],
            }
        ]
        return app_list

class EmailAddressAdmin(admin.ModelAdmin):
    ...

admin_site = CoreAdminSite(name="admin")
admin_site.register(User, UserAdmin)
admin_site.register(EmailAddress, EmailAddressAdmin)

