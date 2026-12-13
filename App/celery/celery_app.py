import os
from celery import Celery
from App.config import settings

REDIS_URL = os.getenv("REDIS_URL", settings.redis_url)

celery_app = Celery(
    "ecommerce worker",
    broker=REDIS_URL,
    backend=REDIS_URL,
    include=["App.celery.tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Europe/Rome",
    enable_utc=True,
    result_expires= 3600,
)
