from celery import Celery
from celery.signals import worker_process_init
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)

celery_app = Celery(
    "acadtrans",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["app.tasks.translation_task"]
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Shanghai",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_routes={
        "app.tasks.translation_task.run_translation": {"queue": "translation"}
    }
)


@worker_process_init.connect
def prewarm_ocr_pipeline(**kwargs):
    """
    Prewarm OCR pipeline on each Celery worker process startup.
    This moves PaddleOCRVL/PP-DocLayoutV2 cold start out of first task latency.
    """
    try:
        from app.services.ocr_service import OCRService

        ocr_service = OCRService()
        ocr_service._get_or_create_pipeline()
        logger.info("OCR pipeline prewarmed on worker process startup.")
    except Exception as e:
        # Keep worker startup robust; fallback logic in task still handles failures.
        logger.warning("OCR pipeline prewarm skipped: %s", e)
