import uuid
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.utils import timezone


class SoftDeletionQuerySet(models.QuerySet):
    def delete(self):
        return super().update(deleted_at=timezone.now())

    def hard_delete(self):
        return super().delete()

    def alive(self):
        return self.filter(deleted_at=None)

    def dead(self):
        return self.exclude(deleted_at=None)


class SoftDeletionManager(models.Manager):
    def __init__(self, *args, **kwargs):
        self.alive_only = kwargs.pop("alive_only", True)
        self.active_only = kwargs.pop("active_only", False)
        super().__init__(*args, **kwargs)

    def get_queryset(self):
        qs = SoftDeletionQuerySet(self.model)
        if self.alive_only:
            qs = qs.filter(deleted_at=None)
        if self.active_only:
            qs = qs.filter(is_active=True)
        return qs

    def hard_delete(self):
        return self.get_queryset().hard_delete()


class BaseModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True, editable=False)
    updated_at = models.DateTimeField(auto_now=True, editable=False, db_index=True)
    deleted_at = models.DateTimeField(blank=True, null=True, editable=False)
    is_active = models.BooleanField(default=True)

    objects = SoftDeletionManager()
    active_objects = SoftDeletionManager(active_only=True)
    all_objects = SoftDeletionManager(alive_only=False)

    class Meta:
        abstract = True

    def delete(self):
        self.deleted_at = timezone.now()
        self.save()

    def hard_delete(self):
        super().delete()


class UUIDModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
