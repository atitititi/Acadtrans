from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from app.models.task import TaskStatus


class TaskCreate(BaseModel):
    output_format: str = "md"


class TaskResponse(BaseModel):
    id: str
    filename: str
    output_format: str = "md"
    status: TaskStatus
    total_pages: int
    processed_pages: int
    total_chunks: int
    processed_chunks: int
    progress: float
    error_message: Optional[str] = None
    output_path: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class TaskListResponse(BaseModel):
    tasks: list[TaskResponse]
    total: int
    status_counts: dict[str, int]


class TaskProgressResponse(BaseModel):
    id: str
    status: TaskStatus
    progress: float
    processed_pages: int
    total_pages: int
    processed_chunks: int
    total_chunks: int
    error_message: Optional[str] = None
