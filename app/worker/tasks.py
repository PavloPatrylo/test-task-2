import asyncio
import smtplib
from email.message import EmailMessage
from datetime import datetime, timezone
from sqlalchemy import select, delete
from app.db.database import AsyncSessionLocal
from app.db.models import Task
from app.core.celery_app import celery_app
from app.core.config import settings

def send_email_sync(subject: str, body: str):
    """Синхронна функція для відправки email через SMTP"""
    msg = EmailMessage()
    msg.set_content(body)
    msg["Subject"] = subject
    msg["From"] = settings.SMTP_USER
    msg["To"] = settings.NOTIFICATION_EMAIL

    try:
        # TLS для безпечного з'єднання
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
            server.starttls()
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.send_message(msg)
        print(f"Лист відправлено: {subject}")
    except Exception as e:
        print(f"Помилка відправки листа: {e}")

@celery_app.task
def notify_task_completed(task_id: int, task_title: str):
    """Фонова задача Celery: відправка листа при виконанні завдання"""
    subject = f"✅ Завдання виконано: {task_title}"
    body = f"Вітаємо! Завдання #{task_id} '{task_title}' було успішно позначено як виконане."
    send_email_sync(subject, body)

async def _process_overdue_tasks_async():
    """Асинхронний пошук, сповіщення та видалення прострочених завдань"""
    async with AsyncSessionLocal() as session:
        now = datetime.now(timezone.utc)
        
        # 1. Знаходимо всі прострочені завдання перед видаленням
        query_find = select(Task).where(Task.due_date < now)
        result = await session.execute(query_find)
        overdue_tasks = result.scalars().all()
        
        if not overdue_tasks:
            return 0

        # 2. Відправляємо листи для кожного простроченого завдання
        for task in overdue_tasks:
            subject = f"❌ Дедлайн пропущено: {task.title}"
            body = f"Завдання #{task.id} '{task.title}' не було виконано до {task.due_date}. Воно буде видалено з системи."
            send_email_sync(subject, body)
        
        # 3. Видаляємо їх з бази
        query_delete = delete(Task).where(Task.due_date < now)
        await session.execute(query_delete)
        await session.commit()
        
        return len(overdue_tasks)

@celery_app.task
def delete_old_tasks():
    """Фонова задача Celery: перевірка прострочених завдань"""
    try:
        deleted_count = asyncio.run(_process_overdue_tasks_async())
        print(f"Видалено та надіслано сповіщення для {deleted_count} завдань.")
        return deleted_count
    except Exception as e:
        print(f"Помилка: {e}")
        return str(e)