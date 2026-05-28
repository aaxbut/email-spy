from django.contrib import admin

from apps.accounts.models import (
    Product,
    Settings,
)
from apps.core.admin import admin_site


class WalletAdmin(admin.ModelAdmin):
    ...

class ProductAdmin(admin.ModelAdmin):
    ...

admin_site.register(Settings, WalletAdmin)
admin_site.register(Product, ProductAdmin)