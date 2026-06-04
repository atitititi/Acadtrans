import asyncio
import uuid
from datetime import datetime, timezone
from sqlalchemy import select, update
from app.core.celery_app import celery_app
from app.core.database import AsyncSessionLocal
from app.models.task import TranslationTask, TaskStatus
from app.services.ocr_service import OCRService, FallbackOCRService
from app.services.translation_service import TranslationService
from app.services.output_service import OutputService
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)


def run_async(coro):
    """Run async coroutine in sync celery task."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@celery_app.task(bind=True, name="app.tasks.translation_task.run_translation", max_retries=2)
def run_translation(self, task_id: str):
    """Main Celery task for PDF translation pipeline."""
    run_async(_run_translation_async(task_id))


async def _run_translation_async(task_id: str):
    async with AsyncSessionLocal() as db:
        # Fetch task
        result = await db.execute(select(TranslationTask).where(TranslationTask.id == task_id))
        task = result.scalar_one_or_none()
        if not task:
            logger.error(f"Task {task_id} not found")
            return

        ocr_service = OCRService()
        translation_service = TranslationService()
        output_service = OutputService()

        try:
            # === Stage 1: OCR Extraction ===
            await _update_task(db, task_id, status=TaskStatus.EXTRACTING, progress=5.0)
            logger.info(f"[{task_id}] Starting OCR extraction")

            try:
                extraction = await ocr_service.extract_text_from_pdf(task.original_path)
            except Exception as e:
                logger.warning(f"PaddleOCR failed, falling back to PyMuPDF: {e}")
                fallback = FallbackOCRService()
                extraction = await fallback.extract_text_from_pdf(task.original_path)

            pages = extraction["pages"]
            total_pages = extraction["total_pages"]

            # Count total chunks for progress tracking
            total_chunks = sum(
                max(1, len(translation_service.split_into_chunks(p.get("text", ""))))
                for p in pages
            )

            await _update_task(
                db, task_id,
                total_pages=total_pages,
                total_chunks=total_chunks,
                progress=15.0
            )

            # === Stage 2: Translation ===
            await _update_task(db, task_id, status=TaskStatus.TRANSLATING, progress=20.0)
            logger.info(f"[{task_id}] Starting translation: {total_pages} pages, {total_chunks} chunks")

            processed_pages = 0
            processed_chunks = 0

            async def on_page_done(current: int, total: int):
                nonlocal processed_pages
                processed_pages = current
                progress = 20.0 + (current / total) * 65.0
                await _update_task(db, task_id, processed_pages=current, progress=progress)

            async def on_chunk_done(current: int, total: int):
                nonlocal processed_chunks
                processed_chunks += 1
                await _update_task(db, task_id, processed_chunks=processed_chunks)

            translated_pages = await translation_service.translate_document(
                pages,
                on_page_done=on_page_done,
                on_chunk_done=on_chunk_done
            )

            # === Stage 3: Output Generation ===
            await _update_task(db, task_id, status=TaskStatus.GENERATING, progress=87.0)
            logger.info(f"[{task_id}] Generating markdown and zip output")
            markdown_path = output_service.generate_markdown(task_id, task.filename, translated_pages)
            output_path = output_service.generate_zip_bundle(task_id, task.filename, markdown_path)

            # === Stage 4: Complete ===
            await _update_task(
                db, task_id,
                status=TaskStatus.COMPLETED,
                progress=100.0,
                output_path=output_path,
                completed_at=datetime.now(timezone.utc)
            )
            logger.info(f"[{task_id}] Translation completed: {output_path}")

        except Exception as e:
            logger.error(f"[{task_id}] Translation failed: {e}", exc_info=True)
            await _update_task(
                db, task_id,
                status=TaskStatus.FAILED,
                error_message=str(e)[:500]
            )
        finally:
            await ocr_service.close()
            await translation_service.close()


async def _update_task(db, task_id: str, **kwargs):
    await db.execute(
        update(TranslationTask)
        .where(TranslationTask.id == task_id)
        .values(**kwargs)
    )
    await db.commit()
