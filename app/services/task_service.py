from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import delete
from fastapi import HTTPException, status
from app.db.models import Task
from app.schemas.task import TaskCreate, TaskUpdate, TaskStatus

from app.worker.tasks import notify_task_completed


async def create_task(db: AsyncSession, task_in: TaskCreate) -> Task:
    """Створює нове завдання в базі"""
    new_task = Task(**task_in.model_dump())
    db.add(new_task)
    await db.commit()
    await db.refresh(new_task)
    return new_task

async def get_tasks(db: AsyncSession, status_filter: TaskStatus | None = None, limit: int = 10, offset: int = 0):
    """Повертає список завдань з підтримкою пагінації та фільтрації за статусом"""
    query = select(Task)
    
    # Якщо передано статус, додаємо фільтр WHERE
    if status_filter:
        query = query.where(Task.status == status_filter.value)
        
    # Додаємо пагінацію LIMIT та OFFSET
    query = query.offset(offset).limit(limit)
    
    result = await db.execute(query)
    return result.scalars().all()

async def get_task_by_id(db: AsyncSession, task_id: int) -> Task:
    """Шукає завдання за ID. Якщо не знайдено - викидає 404 помилку"""
    query = select(Task).where(Task.id == task_id)
    result = await db.execute(query)
    task = result.scalar_one_or_none()
    
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Завдання не знайдено")
    return task

async def update_task(db: AsyncSession, task_id: int, task_in: TaskUpdate) -> Task:
    """Оновлює поля завдання, якщо вони передані"""
    task = await get_task_by_id(db, task_id)
    
    update_data = task_in.model_dump(exclude_unset=True) # Беремо тільки ті поля, що були передані
    for key, value in update_data.items():
        setattr(task, key, value)
        
    await db.commit()
    await db.refresh(task)
    return task


async def complete_task(db: AsyncSession, task_id: int) -> Task:
    task = await get_task_by_id(db, task_id)
    task.status = TaskStatus.completed.value
    
    await db.commit()
    await db.refresh(task)
    
    # Відправляємо задачу в Celery для асинхронного сповіщення
    notify_task_completed.delay(task.id, task.title)
    
    return task

async def delete_task(db: AsyncSession, task_id: int):
    """Видаляє завдання з бази"""
    task = await get_task_by_id(db, task_id)
    await db.delete(task)
    await db.commit()