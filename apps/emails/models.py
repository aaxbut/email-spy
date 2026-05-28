import pathlib
from uuid import uuid4

from django.conf import settings
from django.db import models

from apps.core.storage import PublicAzureStorage


def get_filename(filename):
    extension = '.tmp'
    if isinstance(filename, str):
        extension = pathlib.Path(filename).suffix
    if hasattr(filename, 'file'):
        extension = pathlib.Path(filename.name).suffix
    return f'{uuid4()}{extension}'

def get_upload_photo_path(instance, filename):
    return f"{settings.AZURE_CONTAINER}/email_spy/{instance.email.id}/screenshot/{instance.email.email_id}/{get_filename(filename)}"

class Thread(models.Model):
    thread_id = models.CharField(max_length=255, unique=True)
    snippet = models.TextField(default="", blank=True)

    def __str__(self):
        return f"{self.id} :: {self.snippet}"


class Email(models.Model):

    thread = models.ForeignKey(Thread, on_delete=models.CASCADE)
    email_id = models.CharField(max_length=255, unique=True, blank=False, null=False)
    labels = models.ManyToManyField('Label', related_name='labels')
    internal_date = models.DateTimeField(blank=False, null=False)
    sent_to = models.CharField(max_length=255, blank=False, null=False)
    sent_from = models.CharField(max_length=255, blank=False, null=False)
    received_at = models.DateTimeField(blank=False, null=False)

    def __str__(self):
        return f"{self.id} :: {self.email_id} :: {self.sent_from} :: {self.sent_to}"



class EmailMetadata(models.Model):

    email = models.OneToOneField(Email, on_delete=models.CASCADE)
    subject = models.CharField(max_length=255, blank=False, null=False)
    content_type = models.CharField(max_length=255, blank=False, null=False)
    contains_plaintext = models.TextField(blank=False, null=False)
    email_body = models.TextField(blank=False, null=False)
    screenshot = models.FileField(
        upload_to=get_upload_photo_path,
        blank=False,
        null=False,
        storage=PublicAzureStorage()
    )
    raw = models.TextField(blank=False, null=False)

    def __str__(self):
        return f"{self.subject} :: {self.content_type} :: {self.email.id}"


class Label(models.Model):

    name = models.CharField(max_length=255, blank=False, null=False)

    def __str__(self):
        return f"{self.name}"