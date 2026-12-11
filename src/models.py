"""统一的数据模型定义，用于连接采集器、处理器与导出器。"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal

RegionType = Literal["domestic", "international"]
CategoryType = Literal["sector", "macro"]


@dataclass
class TopicConfig:
    """单个板块或宏观主题的配置模型。"""

    id: str
    name: str
    category: CategoryType
    icon: str
    beginner_intro: str
    key_indicators: list[str] = field(default_factory=list)
    queries: dict[str, list[str]] = field(default_factory=dict)
    match_keywords: list[str] = field(default_factory=list)


@dataclass
class GlossaryTerm:
    """金融初学者术语解释条目。"""

    term: str
    aliases: list[str]
    explanation: str


@dataclass
class NewsItem:
    """标准化的单条新闻数据结构。"""

    title: str
    url: str
    source: str
    published_at: datetime
    topic_id: str
    region: RegionType
    summary: str = ""
    collector: str = ""
    score: float = 0.0
    matched_terms: list[GlossaryTerm] = field(default_factory=list)

    @property
    def region_label(self) -> str:
        return "国内" if self.region == "domestic" else "国际"

    @property
    def published_str(self) -> str:
        return self.published_at.strftime("%Y-%m-%d %H:%M")


@dataclass
class TopicDigest:
    """单个板块整理后的早读摘要。"""

    topic: TopicConfig
    domestic_items: list[NewsItem] = field(default_factory=list)
    international_items: list[NewsItem] = field(default_factory=list)
    glossary_notes: list[GlossaryTerm] = field(default_factory=list)

    @property
    def all_items(self) -> list[NewsItem]:
        return self.domestic_items + self.international_items

    @property
    def total_count(self) -> int:
        return len(self.domestic_items) + len(self.international_items)


@dataclass
class BriefingReport:
    """完整的每日早读报告。"""

    generated_at: datetime
    days_back: int
    digests: list[TopicDigest] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    @property
    def total_news_count(self) -> int:
        return sum(d.total_count for d in self.digests)
