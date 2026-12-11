"""分类与相关性排序处理器：过滤无关噪声并控制各板块数量。"""

from __future__ import annotations

from collections import defaultdict

from src.models import NewsItem, TopicConfig
from src.processors.base import BaseProcessor, PROCESSOR_REGISTRY, ProcessorContext


def _score_relevance(item: NewsItem, topic: TopicConfig) -> float:
    title_l = item.title.lower()
    summary_l = item.summary.lower()
    score = 0.0
    for kw in topic.match_keywords:
        kw_l = kw.lower()
        if kw_l in title_l:
            score += 2.0
        elif kw_l in summary_l:
            score += 1.0
    return score


@PROCESSOR_REGISTRY.register("classifier")
class ClassifierProcessor(BaseProcessor):
    """计算主题相关性得分，按相关度与时间排序，并限制国内/国际条数。"""

    name = "classifier"

    def process(
        self, items: list[NewsItem], context: ProcessorContext
    ) -> list[NewsItem]:
        buckets: dict[tuple[str, str], list[NewsItem]] = defaultdict(list)

        for item in items:
            topic = context.topics.get(item.topic_id)
            if not topic:
                continue
            score = _score_relevance(item, topic)
            if score <= 0:
                continue
            item.score = score
            buckets[(item.topic_id, item.region)].append(item)

        result: list[NewsItem] = []
        max_per_region = context.config.max_per_region
        max_per_topic = context.config.max_items_per_topic

        for topic_id in context.topics:
            dom = sorted(
                buckets.get((topic_id, "domestic"), []),
                key=lambda x: (x.score, x.published_at),
                reverse=True,
            )[:max_per_region]
            intl = sorted(
                buckets.get((topic_id, "international"), []),
                key=lambda x: (x.score, x.published_at),
                reverse=True,
            )[:max_per_region]

            combined = dom + intl
            if len(combined) > max_per_topic:
                # 尽量均衡保留国内与国际新闻
                half = max(1, max_per_topic // 2)
                dom_keep = dom[:half]
                intl_keep = intl[: max_per_topic - len(dom_keep)]
                combined = dom_keep + intl_keep

            result.extend(combined)

        return result
