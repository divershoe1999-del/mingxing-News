"""去重处理器：过滤相同链接与高度相似的新闻标题。"""

from __future__ import annotations

from difflib import SequenceMatcher
import re

from src.models import NewsItem
from src.processors.base import BaseProcessor, PROCESSOR_REGISTRY, ProcessorContext


def _normalize_title(title: str) -> str:
    # 去掉常见媒体后缀（如 " - Reuters", "｜财联社"）
    stripped = re.split(r"\s[-—|｜]\s", title)[0]
    return re.sub(r"[\W_]+", "", stripped.lower())


@PROCESSOR_REGISTRY.register("dedup")
class DedupProcessor(BaseProcessor):
    """按主题内 URL 精确去重 + 标题模糊相似度去重。"""

    name = "dedup"
    similarity_threshold: float = 0.82

    def process(
        self, items: list[NewsItem], context: ProcessorContext
    ) -> list[NewsItem]:
        # 优先保留发布时间更新、摘要更完整的新闻
        sorted_items = sorted(
            items,
            key=lambda x: (x.published_at, len(x.summary)),
            reverse=True,
        )

        kept: list[NewsItem] = []
        seen_urls: set[tuple[str, str]] = set()
        seen_titles_by_topic: dict[str, list[str]] = {}

        for item in sorted_items:
            url_key = (item.topic_id, item.url.split("?")[0].strip())
            if url_key in seen_urls:
                continue

            norm = _normalize_title(item.title)
            if not norm:
                continue

            existing_titles = seen_titles_by_topic.setdefault(item.topic_id, [])
            is_dup = any(
                norm == old
                or SequenceMatcher(None, norm, old).ratio() >= self.similarity_threshold
                for old in existing_titles
            )
            if is_dup:
                continue

            seen_urls.add(url_key)
            existing_titles.append(norm)
            kept.append(item)

        return kept
