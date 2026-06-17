from fastapi import APIRouter, Depends, Query, status, Request
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.db.database import get_db
from app.schemas.task import TaskCreate, TaskUpdate, TaskResponse, TaskStatus
from app.services import task_service

router = APIRouter()
# Створюємо екземпляр лімітера для цього роутера
limiter = Limiter(key_func=get_remote_address)

# Обмеження: 5 запитів на хвилину для створення
@router.post("/", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("5/minute")
async def create_task(request: Request, task_in: TaskCreate, db: AsyncSession = Depends(get_db)):
    return await task_service.create_task(db, task_in)

# Обмеження: 10 запитів на хвилину для отримання списку
@router.get("/", response_model=List[TaskResponse])
@limiter.limit("10/minute")
async def read_tasks(
    request: Request,
    status_filter: TaskStatus | None = Query(None, alias="status"),
    limit: int = Query(10, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db)
):
    return await task_service.get_tasks(db, status_filter, limit, offset)

@router.get("/{task_id}", response_model=TaskResponse)
@limiter.limit("10/minute")
async def read_task(request: Request, task_id: int, db: AsyncSession = Depends(get_db)):
    return await task_service.get_task_by_id(db, task_id)

@router.patch("/{task_id}", response_model=TaskResponse)
@limiter.limit("5/minute")
async def update_task(request: Request, task_id: int, task_in: TaskUpdate, db: AsyncSession = Depends(get_db)):
    return await task_service.update_task(db, task_id, task_in)

@router.patch("/{task_id}/complete", response_model=TaskResponse)
@limiter.limit("5/minute")
async def complete_task_endpoint(request: Request, task_id: int, db: AsyncSession = Depends(get_db)):
    return await task_service.complete_task(db, task_id)

@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
@limiter.limit("5/minute")
async def delete_task(request: Request, task_id: int, db: AsyncSession = Depends(get_db)):
    await task_service.delete_task(db, task_id)