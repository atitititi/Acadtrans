import uuid
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, UploadFile, File, HTTPException, Depends, Query
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, delete
from app.core.database import get_db
from app.core.config import settings
from app.models.task import TranslationTask, TaskStatus
from app.schemas.task import TaskResponse, TaskListResponse, TaskProgressResponse
from app.tasks.translation_task import run_translation
import logging

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.post("/upload", response_model=TaskResponse)
async def upload_pdf(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db)
):
    """Upload a PDF and create a translation task."""
    # Validate file type
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(400, "Only PDF files are supported")

    # Check file size
    max_size = settings.MAX_FILE_SIZE_MB * 1024 * 1024
    content = await file.read()
    if len(content) > max_size:
        raise HTTPException(413, f"File too large. Max size: {settings.MAX_FILE_SIZE_MB}MB")

    # Save upload
    task_id = str(uuid.uuid4())
    upload_dir = Path(settings.UPLOAD_DIR)
    upload_dir.mkdir(parents=True, exist_ok=True)
    upload_path = upload_dir / f"{task_id}_{file.filename}"

    with open(upload_path, "wb") as f:
        f.write(content)

    # Create DB record
    task = TranslationTask(
        id=task_id,
        filename=file.filename,
        original_path=str(upload_path),
        output_format="md",
        status=TaskStatus.PENDING
    )
    db.add(task)
    await db.commit()
    await db.refresh(task)

    # Dispatch Celery task
    celery_task = run_translation.apply_async(args=[task_id], queue="translation")
    task.celery_task_id = celery_task.id
    await db.commit()
    await db.refresh(task)

    logger.info(f"Task {task_id} created for {file.filename}")
    return TaskResponse.model_validate(task)


@router.get("/", response_model=TaskListResponse)
async def list_tasks(
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    status: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    """List all translation tasks with pagination."""
    query = select(TranslationTask).order_by(TranslationTask.created_at.desc())
    count_query = select(func.count()).select_from(TranslationTask)

    if status:
        try:
            status_enum = TaskStatus(status)
            query = query.where(TranslationTask.status == status_enum)
            count_query = count_query.where(TranslationTask.status == status_enum)
        except ValueError:
            pass

    total_result = await db.execute(count_query)
    total = total_result.scalar()

    query = query.offset((page - 1) * size).limit(size)
    result = await db.execute(query)
    tasks = result.scalars().all()

    status_rows = await db.execute(
        select(TranslationTask.status, func.count())
        .group_by(TranslationTask.status)
    )
    status_counts = {
        TaskStatus.PENDING.value: 0,
        TaskStatus.EXTRACTING.value: 0,
        TaskStatus.TRANSLATING.value: 0,
        TaskStatus.GENERATING.value: 0,
        TaskStatus.COMPLETED.value: 0,
        TaskStatus.FAILED.value: 0,
    }
    for task_status, count in status_rows.all():
        if task_status:
            key = task_status.value if isinstance(task_status, TaskStatus) else str(task_status)
            status_counts[key] = int(count)

    return TaskListResponse(
        tasks=[TaskResponse.model_validate(t) for t in tasks],
        total=total,
        status_counts=status_counts
    )


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(task_id: str, db: AsyncSession = Depends(get_db)):
    """Get a specific task by ID."""
    result = await db.execute(select(TranslationTask).where(TranslationTask.id == task_id))
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(404, "Task not found")
    return TaskResponse.model_validate(task)


@router.get("/{task_id}/progress", response_model=TaskProgressResponse)
async def get_task_progress(task_id: str, db: AsyncSession = Depends(get_db)):
    """Get lightweight progress info for polling."""
    result = await db.execute(select(TranslationTask).where(TranslationTask.id == task_id))
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(404, "Task not found")
    return TaskProgressResponse(
        id=task.id,
        status=task.status,
        progress=task.progress,
        processed_pages=task.processed_pages,
        total_pages=task.total_pages,
        processed_chunks=task.processed_chunks,
        total_chunks=task.total_chunks,
        error_message=task.error_message
    )


@router.get("/{task_id}/download")
async def download_result(task_id: str, db: AsyncSession = Depends(get_db)):
    """Download the translated zip bundle."""
    result = await db.execute(select(TranslationTask).where(TranslationTask.id == task_id))
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(404, "Task not found")
    if task.status != TaskStatus.COMPLETED:
        raise HTTPException(400, f"Task not completed. Current status: {task.status}")
    if not task.output_path or not Path(task.output_path).exists():
        raise HTTPException(404, "Output file not found")

    stem = Path(task.filename).stem
    ext = Path(task.output_path).suffix.lstrip(".") or "zip"
    download_name = f"{stem}_translated.{ext}"
    media_type = "application/zip" if ext == "zip" else "application/octet-stream"
    return FileResponse(
        path=task.output_path,
        filename=download_name,
        media_type=media_type
    )


@router.delete("/{task_id}")
async def delete_task(task_id: str, db: AsyncSession = Depends(get_db)):
    """Delete a task and its associated files."""
    result = await db.execute(select(TranslationTask).where(TranslationTask.id == task_id))
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(404, "Task not found")

    # Clean up uploaded file and generated zip.
    for path in [task.original_path, task.output_path]:
        if path:
            Path(path).unlink(missing_ok=True)

    # Clean up generated markdown and task images.
    stem = Path(task.filename).stem
    markdown_path = Path(settings.OUTPUT_DIR) / f"{task_id}_{stem}_translated.md"
    markdown_path.unlink(missing_ok=True)

    image_dir = Path(settings.OCR_ASSETS_DIR)
    for img in image_dir.glob(f"{task_id}_{stem}_*"):
        if img.is_file():
            img.unlink(missing_ok=True)

    await db.execute(delete(TranslationTask).where(TranslationTask.id == task_id))
    await db.commit()
    return {"message": "Task deleted"}
