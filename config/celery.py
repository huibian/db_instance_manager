import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

app = Celery("db_manager")

app.config_from_object("django.conf:settings", namespace="CELERY")

# 识别 INSTALLED_APPS 下 tasks.py
app.autodiscover_tasks()
