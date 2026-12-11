"""处理层基类与上下文定义。"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from src.config_loader import AppConfig
from src.models import GlossaryTerm, NewsItem, TopicConfig
from src.registry import ModuleRegistry

PROCESSOR_REGISTRY: ModuleRegistry["BaseProcessor"] = ModuleRegistry("处理器")


@dataclass
class ProcessorContext:
    """处理器运行时共享的上下文信息。"""

    config: AppConfig
    topics: dict[str, TopicConfig]
    glossary: list[GlossaryTerm]


class BaseProcessor(ABC):
    """新闻处理管道插件基类（去重、分类、术语增强、AI摘要等）。"""

    name: str = "base"

    @abstractmethod
    def process(
        self, items: list[NewsItem], context: ProcessorContext
    ) -> list[NewsItem]:
        """对新闻列表进行清洗、增强或筛选。"""
