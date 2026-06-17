from celery import Celery
from celery.schedules import crontab
from app.core.config import settings

celery_app = Celery(
    "todo_worker",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=['app.worker.tasks'] 
)

celery_app.conf.timezone = 'UTC'

# Налаштовуємо розклад (Celery Beat)
celery_app.conf.beat_schedule = {
    'delete-overdue-tasks-every-minute': {
        'task': 'app.worker.tasks.delete_old_tasks',
        
        'schedule': crontab(minute='*'), 
    },
}