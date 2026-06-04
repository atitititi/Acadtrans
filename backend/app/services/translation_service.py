import httpx
import re
from typing import List, Callable, Optional, Awaitable
from app.core.config import settings
import logging
import asyncio

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """你是一位专业的学术论文翻译专家，精通英中双语学术翻译。
翻译要求：
1. 保持学术语言的严谨性和专业性
2. 专业术语使用规范的中文学术表达
3. 保留原文的段落结构和格式标记（如 #、**、表格等）
4. 数学公式、变量名、缩写词保持原样不翻译
5. 机构名、人名保留英文或加括号注释
6. 翻译要流畅自然，符合中文表达习惯
7. 直接输出翻译结果，不要添加任何解释"""

USER_PROMPT_TEMPLATE = """以下是一篇英文论文的一个片段，请帮我以该论文作者的语气用中文翻译该片段的内容，记住一定要保持英文表达的含义，但是表述的方式要符合中文的表达习惯，不用直接翻译英文的表达形式，记住一定以改论文作者的语气来表述。
#任务要求
1、重新表述**一定不要遗漏，一定不能遗漏**，否则会收到投诉。
1、对于专有的缩写名词，请直接保留该缩写。
2、对于该领域专有的一些名词，请在中文后面用括弧进行英文专有名词注释。
3、一定要以该论文作者的语气进行表述。
4、论文中如果有论文引用，一定要保留下来。
5、**一定要用中文阅读习惯的表达方式来表述，不要直接翻译，很多英文直接翻译后，中文会非常的别扭，导致阅读体验差。但是一定要忠实原文**
6、保留文本中的markdown格式，保持与英文的文本格式一致，特别是注重一级标题的保留，让阅读有层次感，但是一定不能擅自添加标题，一定要忠实原文，否则你会受到惩罚。
7、文本中公式为latex格式，遇到公式如果公式有错误，请修正后输出，如果没有错误则原样输出即可，不需要任何翻译，输出要保证正确性，公式格式为latex。如果没有公式则不用输出任何公式。
8、不要杜撰任何原文没有的内容，比如公示、没说完的话等，否则你会收到投诉！
#输出要求
请直接开始输出翻译后的内容。禁止在你的回答中包含任何额外的说明、前言或总结性文字（例如“这是翻译好的内容：”、“翻译如下：”等）。你的输出必须且只能是翻译后的正文。
#英文论文如下
{paper_fragment}"""

class TranslationService:
    def __init__(self):
        self.base_url = settings.QWEN_URL
        self.model = settings.QWEN_MODEL
        self.max_tokens = settings.QWEN_MAX_TOKENS
        self.chunk_size = settings.CHUNK_SIZE
        self.chunk_overlap = settings.CHUNK_OVERLAP
        self.client = httpx.AsyncClient(timeout=180.0)

    async def close(self):
        await self.client.aclose()

    def split_into_chunks(self, text: str) -> List[str]:
        """
        Split text into chunks respecting paragraph boundaries.
        Ensures each chunk fits within Qwen's context window.
        """
        # Reserve tokens for system prompt + response
        # Approx 1 token ≈ 4 chars for English, 2 chars for Chinese
        max_chars = self.chunk_size * 3  # conservative estimate

        paragraphs = re.split(r'\n{2,}', text)
        chunks = []
        current_chunk = []
        current_len = 0

        for para in paragraphs:
            para_len = len(para)
            if current_len + para_len > max_chars and current_chunk:
                chunks.append("\n\n".join(current_chunk))
                # Overlap: keep last paragraph for context
                if len(current_chunk) > 1:
                    current_chunk = current_chunk[-1:]
                    current_len = len(current_chunk[0])
                else:
                    current_chunk = []
                    current_len = 0

            # Handle single paragraph exceeding chunk size
            if para_len > max_chars:
                sentences = re.split(r'(?<=[.!?])\s+', para)
                sub_chunk = []
                sub_len = 0
                for sent in sentences:
                    if sub_len + len(sent) > max_chars and sub_chunk:
                        chunks.append(" ".join(sub_chunk))
                        sub_chunk = [sent]
                        sub_len = len(sent)
                    else:
                        sub_chunk.append(sent)
                        sub_len += len(sent) + 1
                if sub_chunk:
                    remaining = " ".join(sub_chunk)
                    current_chunk.append(remaining)
                    current_len += len(remaining)
            else:
                current_chunk.append(para)
                current_len += para_len + 2  # +2 for \n\n

        if current_chunk:
            chunks.append("\n\n".join(current_chunk))

        return [c for c in chunks if c.strip()]

    async def translate_chunk(self, text: str, context_hint: str = "") -> str:
        """Translate a single chunk via Qwen2.5."""
        paper_fragment = text
        # if context_hint:
            # paper_fragment = f"[上下文提示: {context_hint}]\n\n{text}"

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": "你是个很优秀的翻译助手！"},
                {"role": "user", "content": USER_PROMPT_TEMPLATE.format(paper_fragment=paper_fragment)},
            ],
            "max_tokens": min(self.max_tokens - 500, 4096),
            "temperature": 0.01,
            "top_p": 0.9
        }

        for attempt in range(3):
            try:
                response = await self.client.post(
                    f"{self.base_url}/chat/completions",
                    json=payload
                )
                response.raise_for_status()
                data = response.json()
                # print(data)
                raw_text = data["choices"][0]["message"]["content"]
                return self._remove_think_blocks(raw_text)
            except httpx.HTTPStatusError as e:
                logger.warning(f"HTTP error on attempt {attempt+1}: {e}")
                if attempt == 2:
                    raise
                await asyncio.sleep(2 ** attempt)
            except Exception as e:
                logger.error(f"Translation error on attempt {attempt+1}: {e}")
                if attempt == 2:
                    raise
                await asyncio.sleep(2 ** attempt)

    def _remove_think_blocks(self, text: str) -> str:
        """Only remove model reasoning blocks wrapped by <think> tags."""
        cleaned = re.sub(r"<think>.*?</think>", "", text or "", flags=re.IGNORECASE | re.DOTALL)
        cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
        return cleaned.strip()

    async def translate_page(
        self,
        page_text: str,
        on_chunk_done: Optional[Callable[[int, int], Awaitable[None]]] = None
    ) -> str:
        """Translate a full page, chunking as needed."""
        if not page_text.strip():
            return ""

        chunks = self.split_into_chunks(page_text)
        if not chunks:
            return ""

        translated_parts = []
        context_hint = ""

        for i, chunk in enumerate(chunks):
            translated = await self.translate_chunk(chunk, context_hint)
            translated_parts.append(translated)

            # Use last sentence of translation as context for next chunk
            sentences = translated.split("。")
            if sentences:
                context_hint = sentences[-1][:100] if sentences[-1] else ""

            if on_chunk_done:
                await on_chunk_done(i + 1, len(chunks))

        return "\n\n".join(translated_parts)

    async def translate_document(
        self,
        pages: List[dict],
        on_page_done: Optional[Callable[[int, int], Awaitable[None]]] = None,
        on_chunk_done: Optional[Callable[[int, int], Awaitable[None]]] = None
    ) -> List[dict]:
        """Translate all pages of a document."""
        translated_pages = []

        for i, page in enumerate(pages):
            page_text = page.get("text", "")
            translated_text = await self.translate_page(page_text, on_chunk_done)

            translated_pages.append({
                "page_num": page["page_num"],
                "original_text": page_text,
                "translated_text": translated_text,
                "blocks": page.get("blocks", [])
            })

            if on_page_done:
                await on_page_done(i + 1, len(pages))

        return translated_pages
