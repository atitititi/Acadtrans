from pathlib import Path
from typing import List, Dict, Any
import zipfile
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)


class OutputService:
    def __init__(self):
        self.output_dir = Path(settings.OUTPUT_DIR)
        self.asset_dir = Path(settings.OCR_ASSETS_DIR)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.asset_dir.mkdir(parents=True, exist_ok=True)

    def generate_markdown(self, task_id: str, filename: str, translated_pages: List[Dict[str, Any]]) -> str:
        """Generate a Markdown file from translated pages."""
        stem = Path(filename).stem
        output_path = self.output_dir / f"{task_id}_{stem}_translated.md"

        lines = [
            f"# {stem} — 中文翻译",
            "",
            f"> 原文件：{filename}",
            f"> 翻译页数：{len(translated_pages)}",
            "",
            "---",
            ""
        ]

        for page in translated_pages:
            page_num = page["page_num"]
            # lines.append(f"## 第 {page_num} 页")
            # lines.append("")
            translated = page.get("translated_text", "").strip()
            if translated:
                lines.append(translated)
            else:
                lines.append("*（本页无文字内容）*")
            # lines.append("")
            # lines.append("---")
            # lines.append("")

        content = "\n".join(lines)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(content)

        logger.info(f"Markdown output: {output_path}")
        return str(output_path)

    def generate_zip_bundle(self, task_id: str, filename: str, markdown_path: str) -> str:
        """
        Package markdown and task-related images into one zip file.
        Zip layout:
        - <stem>_translated.md
        - imgs/<image files>
        """
        stem = Path(filename).stem
        zip_path = self.output_dir / f"{task_id}_{stem}_translated.zip"
        markdown_file = Path(markdown_path)
        doc_key_prefix = f"{task_id}_{stem}_"

        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            if markdown_file.exists():
                zf.write(markdown_file, arcname=f"{stem}_translated.md")

            for image_path in sorted(self.asset_dir.glob(f"{doc_key_prefix}*")):
                if image_path.is_file():
                    zf.write(image_path, arcname=f"imgs/{image_path.name}")

        logger.info(f"Zip output: {zip_path}")
        return str(zip_path)
