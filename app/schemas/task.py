from pydantic import BaseModel, ConfigDict, Field
from typing import Optional
from datetime import datetime
from enum import Enum

class TaskStatus(str, Enum):
    pending = "pending"
    completed = "completed"

class TaskBase(BaseModel):
    title: str = Field(..., max_length=255, description="Назва завдання")
    description: Optional[str] = Field(None, description="Опис завдання")
    due_date: Optional[datetime] = Field(None, description="Дедлайн виконання")

class TaskCreate(TaskBase):
    pass

# Схема для PATCH-запиту 
class TaskUpdate(BaseModel):
    title: Optional[str] = Field(None, max_length=255)
    description: Optional[str] = None
    due_date: Optional[datetime] = None
    status: Optional[TaskStatus] = None

# Схема для відповіді API 
class TaskResponse(TaskBase):
    id: int
    status: TaskStatus
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)