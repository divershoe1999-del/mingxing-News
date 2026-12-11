"""金融初学者辅助处理器：为新闻自动匹配通俗术语解释。"""

from __future__ import annotations

import re

from src.models import GlossaryTerm, NewsItem
from src.processors.base import BaseProcessor, PROCESSOR_REGISTRY, ProcessorContext


def _term_in_text(alias: str, text: str) -> bool:
    # 英文缩写仅检查前后非英文字母边界，兼容“下调LPR并...”这类中英混排写法
    if alias.isascii() and alias.isalpha() and len(alias) <= 5:
        pattern = rf"(?<![A-Za-z]){re.escape(alias)}(?![A-Za-z])"
        return re.search(pattern, text, flags=re.IGNORECASE) is not None
    return alias.lower() in text.lower()


@PROCESSOR_REGISTRY.register("beginner_helper")
class BeginnerHelperProcessor(BaseProcessor):
    """扫描标题与摘要，关联 glossary.yaml 中的新手金融词典条目。"""

    name = "beginner_helper"

    def process(
        self, items: list[NewsItem], context: ProcessorContext
    ) -> list[NewsItem]:
        if not context.config.beginner_mode:
            return items

        for item in items:
            haystack = f"{item.title} {item.summary}"
            matched: list[GlossaryTerm] = []
            for entry in context.glossary:
                if any(_term_in_text(alias, haystack) for alias in entry.aliases):
                    matched.append(entry)
            item.matched_terms = matched

        return items
