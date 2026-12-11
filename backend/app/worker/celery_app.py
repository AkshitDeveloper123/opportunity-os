from celery import Celery
from celery.schedules import crontab

from app.core.config import get_settings

settings = get_settings()
broker = settings.redis_url or "memory://"

celery_app = Celery(
    "opportunityos",
    broker=broker,
    backend=broker if settings.redis_url else None,
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_acks_late=True,
    beat_schedule={
        "sync-hackalendar-every-6h": {
            "task": "opportunityos.sync_source",
            "args": ("hackalendar",),
            "schedule": crontab(minute=15, hour="*/6"),
        },
        "sync-brabble-every-6h": {
            "task": "opportunityos.sync_source",
            "args": ("brabble",),
            "schedule": crontab(minute=30, hour="*/6"),
        },
    },
)
