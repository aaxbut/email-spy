from uuid import uuid4
import pathlib
from django.conf import settings
from django.utils import timezone
from django_advance_thumbnail import AdvanceThumbnailField

from django.db import models

from apps.core.storage import PublicAzureStorage
from apps.core.models import UUIDModel


def get_filename(filename):
    extension = '.tmp'
    if isinstance(filename, str):
        extension = pathlib.Path(filename).suffix
    if hasattr(filename, 'file'):
        extension = pathlib.Path(filename.name).suffix
    return f'{uuid4()}{extension}'

def get_upload_screen_shoot(instance, filename):
    return (
        f"{settings.AZURE_CONTAINER}/email_spy/funnel/{instance.funnel.id}-{instance.funnel.version}/page/"
        f"{instance.id}/screenshot/{get_filename(filename)}"
    )

def get_upload_archive(instance, filename):
    return (
        f"{settings.AZURE_CONTAINER}/email_spy/funnel/{instance.id}-{instance.version}/archive/"
        f"{get_filename(filename)}"
    )

def get_upload_thumbnail(instance, filename):
    return (
        f"{settings.AZURE_CONTAINER}/email_spy/funnel/{instance.funnel.id}-{instance.funnel.version}/page/"
        f"{instance.id}/thumbnail/{get_filename(filename)}"
    )


class Brand(UUIDModel):
    name = models.CharField(max_length=255, unique=True)

    def __str__(self):
        return f"{self.name}"

    class Meta:
        verbose_name = 'Brand'
        verbose_name_plural = 'Brands'

class Domain(UUIDModel):
    brand = models.ForeignKey(Brand, on_delete=models.CASCADE, blank=True, null=True)
    url = models.URLField()

    def __str__(self):
        return f"{self.url}"

    class Meta:
        verbose_name = 'Domain'
        verbose_name_plural = 'Domains'



class Country(UUIDModel):
    name = models.CharField(max_length=255)

    def __str__(self):
        return f"{self.name}"

    class Meta:
        verbose_name = 'Country'
        verbose_name_plural = 'Countries'



class Campaign(UUIDModel):
    name = models.CharField(blank=False, null=False)
    description = models.TextField(blank=True, null=True)
    starting_url = models.URLField(blank=True, null=True, max_length=5000)
    domain = models.ForeignKey(Domain, on_delete=models.PROTECT, related_name='campaigns', blank=True, null=True)
    brand = models.ForeignKey(Brand, on_delete=models.PROTECT, related_name='campaigns', blank=True, null=True)
    metadata = models.JSONField(blank=True, null=True, default=dict)
    users = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name='funnels', blank=True)
    tags = models.ManyToManyField('funnels.Tag', related_name='campaigns', blank=True)
    cost = models.PositiveIntegerField(default=1, blank=False, null=False)

    def __str__(self):
        return f"{self.name} :: {self.brand}"

    @property
    def last_version(self):
        return self.funnels.order_by('-version').first()

    def is_unlocked(self, user):
        # Additional check, user is premium
        # user already pay of this funnel
        if user.is_staff:
            return user.is_staff

        if user.settings and user.settings.expires_at:
            return all([user.settings.expires_at > timezone.now(), user in self.users.all()])
        return False

    class Meta:
        verbose_name = 'Campaign'
        verbose_name_plural = 'Campaigns'


class Funnel(UUIDModel):
    seen = models.DateTimeField(blank=True, null=True)
    campaign = models.ForeignKey(Campaign, on_delete=models.CASCADE, related_name='funnels')
    version = models.PositiveSmallIntegerField(default=1)
    metadata = models.JSONField(blank=True, null=True, default=dict)
    url = models.URLField(blank=True, max_length=5000)
    is_done = models.BooleanField(default=False)
    country = models.ForeignKey(
        Country,
        on_delete=models.DO_NOTHING,
        related_name='funnels',
        blank=True, null=True
    )
    archive = models.FileField(
        max_length=500,
        upload_to=get_upload_archive,
        blank=True,
        null=True,
        storage=PublicAzureStorage()
    )


    def __str__(self):
        return f"{self.campaign.name} :: {self.version}"

    class Meta:
        verbose_name = 'Funnel'
        verbose_name_plural = 'Funnels'
        ordering = ('version',)


class Subscription(UUIDModel):
    funnel = models.ForeignKey(
        Funnel,
        on_delete=models.CASCADE,
        related_name='subscriptions',
        blank=True,
        null=True
    )
    title = models.CharField(max_length=255, blank=True, null=True)
    duration = models.CharField(max_length=255, blank=True, null=True)
    price = models.CharField(max_length=255, blank=True, null=True)
    element = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"{self.title} : {self.price}"

    class Meta:
        verbose_name = 'Subscription'
        verbose_name_plural = 'Subscriptions'


class Page(UUIDModel):
    step = models.PositiveSmallIntegerField()
    funnel = models.ForeignKey(Funnel, on_delete=models.CASCADE, related_name='pages')
    is_paywall = models.BooleanField(default=False)
    url = models.URLField(blank=True, max_length=5000)
    html = models.TextField(blank=True)
    screenshot = models.ImageField(
        max_length=500,
        upload_to=get_upload_screen_shoot,
        blank=True,
        null=True,
        storage=PublicAzureStorage()
    )
    thumbnail = AdvanceThumbnailField(
        source_field='screenshot',
        max_length=500,
        upload_to=get_upload_thumbnail,
        blank=True,
        null=True,
        storage=PublicAzureStorage(),
        size=(300, 300)
    )

    class Meta:
        verbose_name = 'Page'
        verbose_name_plural = 'Pages'
        ordering = ('step', )

    def __str__(self):
        return f"{self.funnel.id} :: {self.step}"


class Tag(UUIDModel):
    name = models.CharField(max_length=255, null=True, blank=True)
    color = models.CharField(max_length=7, blank=True, null=True, default='#4CAF50')

    def __str__(self):
        return f"{self.name}"

    class Meta:
        verbose_name = 'Tag'
        verbose_name_plural = 'Tags'

