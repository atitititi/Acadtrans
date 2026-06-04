from sqlalchemy import Column, String, Integer, Float, DateTime, Text, Enum
from sqlalchemy.sql import func
import enum
from app.core.database import Base


class TaskStatus(str, enum.Enum):
    PENDING = "pending"
    EXTRACTING = "extracting"
    TRANSLATING = "translating"
    GENERATING = "generating"
    COMPLETED = "completed"
    FAILED = "failed"


class TranslationTask(Base):
    __tablename__ = "translation_tasks"

    id = Column(String(36), primary_key=True)
    filename = Column(String(255), nullable=False)
    original_path = Column(String(512), nullable=False)
    output_format = Column(String(10), default="md")  # md only
    status = Column(Enum(TaskStatus), default=TaskStatus.PENDING)

    total_pages = Column(Integer, default=0)
    processed_pages = Column(Integer, default=0)
    total_chunks = Column(Integer, default=0)
    processed_chunks = Column(Integer, default=0)
    progress = Column(Float, default=0.0)

    error_message = Column(Text, nullable=True)
    output_path = Column(String(512), nullable=True)
    celery_task_id = Column(String(255), nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)
