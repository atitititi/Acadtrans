import httpx
from fastapi import APIRouter
from app.core.config import settings

router = APIRouter(prefix="/health", tags=["health"])


@router.get("/")
async def health_check():
    return {"status": "ok", "app": settings.APP_NAME}


@router.get("/services")
async def check_services():
    """Check connectivity to AI services."""
    results = {}

    async with httpx.AsyncClient(timeout=5.0) as client:
        # Check PaddleOCR
        try:
            r = await client.get(f"{settings.PADDLE_OCR_URL}/models")
            results["paddle_ocr"] = {"status": "ok", "code": r.status_code}
        except Exception as e:
            results["paddle_ocr"] = {"status": "error", "error": str(e)}

        # Check Qwen
        try:
            r = await client.get(f"{settings.QWEN_URL}/models")
            results["qwen"] = {"status": "ok", "code": r.status_code}
        except Exception as e:
            results["qwen"] = {"status": "error", "error": str(e)}

    return results
