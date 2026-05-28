from django.contrib import admin

from apps.core.admin import admin_site
from apps.accounts.models import (
    Settings,
    Product,
)


class WalletAdmin(admin.ModelAdmin):
    ...

class ProductAdmin(admin.ModelAdmin):
    ...

admin_site.register(Settings, WalletAdmin)
admin_site.register(Product, ProductAdmin)