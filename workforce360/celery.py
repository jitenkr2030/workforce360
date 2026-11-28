"""Celery configuration for WorkForce 360."""
import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "workforce360.settings")

app = Celery("workforce360")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()


@app.task(bind=True)
def debug_task(self):
    print(f"Request: {self.request!r}")
