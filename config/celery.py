import os

from celery import Celery
from celery.schedules import crontab

from django.conf import settings

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

app = Celery(settings.CELERY_BACKEND_NAME)

app.config_from_object('django.conf:settings', namespace='CELERY')

app.conf.beat_schedule = {
    'email_spy_processing': {
        'task': 'apps.emails.tasks.email_spy',
        'schedule': crontab(minute=0, hour=0),
    },
}

app.conf.timezone = 'UTC'

app.autodiscover_tasks()
