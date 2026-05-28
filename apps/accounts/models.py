from django.utils.translation import gettext_lazy as _
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.conf import settings
from apps.core.models import UUIDModel


class Settings(UUIDModel):

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    credits = models.IntegerField(default=0, null=False, blank=False)
    customer_id = models.CharField(max_length=255, null=True, blank=True, default='')
    expires_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f'{self.id} :{self.user} {self.customer_id}'

class Product(UUIDModel):

    PAYMENT_CHOICES = [
        ("subscription", "Subscription"),
        ("payment", "Payment"),

    ]

    name = models.CharField(_('Name'), max_length=100, unique=True)
    code = models.CharField(_('Code'), max_length=100, unique=True)
    type = models.CharField(
        _('Type'),
        max_length=100,
        null=False,
        blank=False,
        default='subscription',
        choices=PAYMENT_CHOICES,
    )
    description = models.TextField(_('Description'), blank=True, null=True)
    price = models.DecimalField(_('Price'), max_digits=100, decimal_places=2, default=0.0, null=False, blank=False)
    credits = models.IntegerField(default=0, null=False, blank=False)
    image = models.ImageField(_('Image'), upload_to='products', blank=True, null=True)

    def __str__(self):
        return f'{self.id} :{self.name} {self.type}'

