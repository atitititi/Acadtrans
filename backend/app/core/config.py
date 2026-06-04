from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "AcadTrans"
    DEBUG: bool = False
    SECRET_KEY: str = "dev-secret-key"

    DATABASE_URL: str = "sqlite+aiosqlite:///./acadtrans.db"

    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/1"

    PADDLE_OCR_URL: str = "http://localhost:8000/v1"
    PADDLE_OCR_MODEL_NAME: str = "paddleocr"
    PADDLE_LAYOUT_MODEL_NAME: str = "PP-DocLayoutV2"
    PADDLE_LAYOUT_MODEL_DIR: str = "/data2/hongxiang/vllm_my/models/PaddlePaddle/PaddleOCR-VL/PP-DocLayoutV2"
    QWEN_URL: str = "http://localhost:8001/v1"
    QWEN_MODEL: str = "zhuo10/qwen-2.5-trans-0.5B-V1"
    QWEN_MAX_TOKENS: int = 5200
    CHUNK_SIZE: int = 2000
    CHUNK_OVERLAP: int = 200

    UPLOAD_DIR: str = "./uploads"
    OUTPUT_DIR: str = "./outputs"
    OCR_ASSETS_DIR: str = "./outputs/imgs"
    MAX_FILE_SIZE_MB: int = 50

    def _resolve_path(self, path_value: str) -> str:
        path = Path(path_value)
        if path.is_absolute():
            return str(path)
        return str((BACKEND_DIR / path).resolve())

    def ensure_dirs(self):
        self.UPLOAD_DIR = self._resolve_path(self.UPLOAD_DIR)
        self.OUTPUT_DIR = self._resolve_path(self.OUTPUT_DIR)
        self.OCR_ASSETS_DIR = self._resolve_path(self.OCR_ASSETS_DIR)
        Path(self.UPLOAD_DIR).mkdir(parents=True, exist_ok=True)
        Path(self.OUTPUT_DIR).mkdir(parents=True, exist_ok=True)
        Path(self.OCR_ASSETS_DIR).mkdir(parents=True, exist_ok=True)


settings = Settings()
settings.ensure_dirs()
