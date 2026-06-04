import fitz  # PyMuPDF
import asyncio
import re
import shutil
import tempfile
import threading
from pathlib import Path
from typing import List, Dict, Any
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)

_PIPELINE_INSTANCE = None
_PIPELINE_LOCK = threading.Lock()


class OCRService:
    def __init__(self):
        self._asset_root = Path(settings.OCR_ASSETS_DIR)
        self._asset_root.mkdir(parents=True, exist_ok=True)

    async def close(self):
        """Kept for interface compatibility."""
        return

    async def extract_text_from_pdf(self, pdf_path: str) -> Dict[str, Any]:
        """
        Extract text from PDF using PaddleOCRVL with PP-DocLayoutV2.
        Returns structured content with pages and blocks.
        """
        try:
            pipeline = self._get_or_create_pipeline()
            output = await asyncio.to_thread(pipeline.predict, pdf_path)
            doc_key = Path(pdf_path).stem

            pages: List[Dict[str, Any]] = []
            for i, page_result in enumerate(output):
                page_num = i + 1
                text = self._extract_text_from_page_result(page_result, page_num, doc_key)
                pages.append({
                    "page_num": page_num,
                    "text": text,
                    "blocks": self._parse_blocks(text)
                })

            return {
                "total_pages": len(pages),
                "pages": pages
            }
        except Exception as e:
            logger.error("PaddleOCRVL extraction failed: %s", e, exc_info=True)
            raise

    def _get_or_create_pipeline(self):
        global _PIPELINE_INSTANCE
        if _PIPELINE_INSTANCE is not None:
            return _PIPELINE_INSTANCE

        with _PIPELINE_LOCK:
            if _PIPELINE_INSTANCE is not None:
                return _PIPELINE_INSTANCE

            from paddleocr import PaddleOCRVL  # lazy import to keep startup light

            logger.info("Initializing PaddleOCRVL pipeline (cold start)...")
            _PIPELINE_INSTANCE = PaddleOCRVL(
                vl_rec_api_model_name=settings.PADDLE_OCR_MODEL_NAME,
                vl_rec_backend="vllm-server",
                vl_rec_server_url=settings.PADDLE_OCR_URL,
                layout_detection_model_name=settings.PADDLE_LAYOUT_MODEL_NAME,
                layout_detection_model_dir=settings.PADDLE_LAYOUT_MODEL_DIR,
            )
            logger.info("PaddleOCRVL pipeline initialized.")
            return _PIPELINE_INSTANCE

    def _extract_text_from_page_result(self, page_result: Any, page_num: int, doc_key: str) -> str:
        """
        Extract plain markdown text from PaddleOCRVL page result.
        Persist only images into outputs/imgs and keep markdown content in memory.
        """
        try:
            with tempfile.TemporaryDirectory() as tmp_dir:
                tmp_dir_path = Path(tmp_dir)
                md_path = tmp_dir_path / f"page_{page_num:03d}.md"
                page_result.save_to_markdown(save_path=str(md_path))

                if md_path.exists():
                    text = md_path.read_text(encoding="utf-8").strip()
                    if text:
                        text = self._persist_images_and_rewrite_links(
                            markdown_text=text,
                            temp_root=tmp_dir_path,
                            doc_key=doc_key,
                            page_num=page_num,
                        )
                        return text
        except Exception:
            logger.warning("save_to_markdown failed on page %s", page_num, exc_info=True)

        # Best-effort fallback for differing PaddleOCRVL result structures.
        for attr in ("markdown", "text", "content"):
            value = getattr(page_result, attr, None)
            if isinstance(value, str) and value.strip():
                return value.strip()
        return str(page_result).strip()

    def _persist_images_and_rewrite_links(
        self, markdown_text: str, temp_root: Path, doc_key: str, page_num: int
    ) -> str:
        """
        Copy markdown referenced images into outputs/imgs/ and rewrite links.
        """
        md_pattern = r"!\[([^\]]*)\]\(([^)]+)\)"
        html_pattern = r'(<img\b[^>]*\bsrc\s*=\s*)(["\'])([^"\']+)(["\'])'

        def _copy_and_get_dst(raw_rel_path: str) -> str:
            rel_path = raw_rel_path.split("?", 1)[0].split("#", 1)[0]
            src_path = (temp_root / rel_path).resolve()
            if not src_path.exists() or not src_path.is_file():
                return ""

            stem = src_path.stem
            suffix = src_path.suffix or ".jpg"
            dst_name = f"{doc_key}_p{page_num:03d}_{stem}{suffix}"
            dst_path = self._asset_root / dst_name
            shutil.copy2(src_path, dst_path)
            # return f"outputs/imgs/{dst_name}"
            return f"./imgs/{dst_name}"

        def _replace_md(match: re.Match[str]) -> str:
            alt_text = match.group(1)
            dst = _copy_and_get_dst(match.group(2).strip())
            if not dst:
                return match.group(0)
            return f"![{alt_text}]({dst})"

        def _replace_html(match: re.Match[str]) -> str:
            prefix = match.group(1)
            quote_l = match.group(2)
            src = match.group(3).strip()
            quote_r = match.group(4)
            dst = _copy_and_get_dst(src)
            if not dst:
                return match.group(0)
            return f"{prefix}{quote_l}{dst}{quote_r}"

        content = re.sub(md_pattern, _replace_md, markdown_text)
        content = re.sub(html_pattern, _replace_html, content, flags=re.IGNORECASE)
        return content

    def _parse_blocks(self, text: str) -> List[Dict[str, Any]]:
        """Parse OCR text into semantic blocks."""
        blocks = []
        paragraphs = text.split("\n\n")
        for para in paragraphs:
            para = para.strip()
            if not para:
                continue
            block_type = "paragraph"
            if para.startswith("#"):
                block_type = "heading"
            elif "|" in para and para.count("|") > 2:
                block_type = "table"
            elif any(para.startswith(p) for p in ["$$", "\\[", "Equation"]):
                block_type = "equation"

            blocks.append({
                "type": block_type,
                "content": para
            })
        return blocks


class FallbackOCRService:
    """Uses PyMuPDF for text extraction when PaddleOCR is unavailable."""

    async def extract_text_from_pdf(self, pdf_path: str) -> Dict[str, Any]:
        doc = fitz.open(pdf_path)
        result = {
            "total_pages": len(doc),
            "pages": []
        }

        for page_num in range(len(doc)):
            page = doc[page_num]
            blocks_raw = page.get_text("blocks")
            blocks = []
            full_text_parts = []

            for b in blocks_raw:
                text = b[4].strip()
                if not text:
                    continue
                full_text_parts.append(text)
                blocks.append({
                    "type": "paragraph",
                    "content": text
                })

            result["pages"].append({
                "page_num": page_num + 1,
                "text": "\n\n".join(full_text_parts),
                "blocks": blocks
            })

        doc.close()
        return result
